"""Rotate only the seed credentials, then check the running local REST API."""

import json
import secrets
import sys
from http.client import HTTPConnection

import sqlalchemy as sa

from app.database import database_url, digest, tokens


def rotate(engine):
    clients = {"ateeksh": "claude-code", "teammate": "antigravity", "outsider": "test"}
    keys = {}
    with engine.begin() as db:
        for user, client in clients.items():
            changed = db.execute(
                tokens.update()
                .where(
                    tokens.c.user_id == user,
                    tokens.c.client == client,
                    tokens.c.revoked.is_(False),
                )
                .values(revoked=True)
            )
            if changed.rowcount != 1:
                raise RuntimeError(
                    f"Expected one active seed credential for {user}. Rotation rolled back."
                )
            keys[user] = secrets.token_urlsafe(32)
            db.execute(
                tokens.insert().values(
                    user_id=user, client=client, digest=digest(keys[user])
                )
            )
    return keys


def request(key, path, expected, data=None):
    connection = HTTPConnection("127.0.0.1", 8000, timeout=10)
    try:
        connection.request(
            "POST" if data else "GET",
            "/api/v1/contexts" + path,
            json.dumps(data) if data else None,
            {"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        )
        response = connection.getresponse()
        if response.status != expected:
            raise RuntimeError(f"Expected HTTP {expected}, got {response.status}")
        return json.load(response)
    finally:
        connection.close()


def check(keys):
    source = "Correction: integration tests are pending.\nDo not deploy.\n"
    saved = request(
        keys["ateeksh"],
        "",
        201,
        {
            "project_id": "demo-shop",
            "recipient_id": "teammate",
            "topic": "inkling-smoke-test",
            "summary": "Synthetic handoff",
            "excerpts": [source],
        },
    )
    path = "/" + saved["id"]
    received = request(keys["teammate"], path, 200)["items"][0]
    if received["id"] != saved["id"] or received["author_id"] != "ateeksh":
        raise RuntimeError("Unexpected handoff")
    excerpt = path + "?excerpt_id=" + received["excerpts"][0]["id"]
    if request(keys["teammate"], excerpt, 200)["excerpt"]["text"] != source:
        raise RuntimeError("Excerpt mismatch")
    request(keys["outsider"], path, 404)
    request(keys["outsider"], excerpt, 404)


if __name__ == "__main__":
    if sys.stdout.isatty():
        sys.exit("Use bash scripts/rotate-demo.sh to keep credentials private.")
    keys = rotate(sa.create_engine(database_url(), hide_parameters=True))
    for user, key in keys.items():
        print(f"INKLING_{user.upper()}_TOKEN={key}", flush=True)
    print("Demo tokens rotated. Checking the local API.", file=sys.stderr)
    check(keys)
