"""Create synthetic development identities once. Print their secrets only at creation."""

import secrets

import sqlalchemy as sa

from .database import database_url, digest, members, projects, tokens, users


def seed(engine):
    clients = {"ateeksh": "claude-code", "teammate": "antigravity", "outsider": "test"}
    keys = {user: secrets.token_urlsafe(32) for user in clients}
    with engine.begin() as db:
        db.execute(users.insert(), [{"id": user} for user in clients])
        db.execute(projects.insert().values(id="demo-shop"))
        db.execute(
            members.insert(),
            [
                {"user_id": user, "project_id": "demo-shop"}
                for user in ("ateeksh", "teammate")
            ],
        )
        db.execute(
            tokens.insert(),
            [
                {"user_id": user, "client": client, "digest": digest(keys[user])}
                for user, client in clients.items()
            ],
        )
    return keys


if __name__ == "__main__":
    for user, key in seed(sa.create_engine(database_url())).items():
        print(f"{user}: {key}")
