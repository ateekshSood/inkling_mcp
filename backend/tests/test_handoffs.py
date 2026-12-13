import os

import pytest
import sqlalchemy as sa
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient

from app.database import members, tokens
from app.main import create_app
from app.seed import seed

PATH = "/api/v1/contexts"
SOURCE = "Correction → DO NOT DEPLOY.\n  Integration tests still pending.\n"
DATA = {
    "project_id": "demo-shop",
    "recipient_id": "teammate",
    "topic": "authentication",
    "summary": "Unit tests passed.",
    "metadata": {"constraints": ["DO NOT DEPLOY"], "integration": "unrun"},
    "excerpts": [SOURCE],
}
FILTERS = {"project_id": "demo-shop", "author_id": "ateeksh", "topic": "authentication"}


@pytest.fixture
def demo(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path}/test.db"
    if os.getenv("INKLING_TEST_POSTGRES") == "1":
        url = "postgresql+psycopg://tester:test@test-db:5432/inkling_test"
    monkeypatch.setenv("DATABASE_URL", url)
    config = Config("alembic.ini")
    command.upgrade(config, "head")
    engine = sa.create_engine(url)
    keys = seed(engine)
    yield (
        engine,
        {name: {"Authorization": f"Bearer {key}"} for name, key in keys.items()},
    )
    engine.dispose()
    command.downgrade(config, "base")


def client():
    return TestClient(create_app(), base_url="http://127.0.0.1:8000")


def rpc(api, auth, method, params):
    res = api.post(
        "/mcp",
        headers={**auth, "Accept": "application/json, text/event-stream"},
        json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params},
    )
    assert res.status_code == 200, res.text
    assert "result" in res.json(), res.text
    return res.json()["result"]


def tool(api, auth, name, args, fail=False):
    result = rpc(api, auth, "tools/call", {"name": name, "arguments": args})
    assert result.get("isError", False) == fail, result
    return result if fail else result["structuredContent"]


def test_restart_and_exact_source(demo):
    engine, keys = demo
    with client() as api:
        assert api.get("/health").status_code == 200
        info = rpc(
            api,
            keys["ateeksh"],
            "initialize",
            {
                "protocolVersion": "2025-11-25",
                "capabilities": {},
                "clientInfo": {"name": "demo", "version": "1"},
            },
        )
        assert info["serverInfo"]["name"] == "Inkling"
        assert {
            t["name"] for t in rpc(api, keys["ateeksh"], "tools/list", {})["tools"]
        } == {
            "share_context",
            "get_context",
            "whoami",
            "list_projects",
            "list_members",
            "create_checkpoint",
            "list_checkpoints",
            "resume_checkpoint",
            "delete_checkpoint",
            "send_message",
            "get_inbox",
            "reply_to_message",
        }
        saved = tool(api, keys["ateeksh"], "share_context", DATA)
        assert saved["client"] == "claude-code" and saved["author_id"] == "ateeksh"
        assert "text" not in saved["excerpts"][0]
    with client() as api:
        auth = keys["teammate"]
        found = tool(api, auth, "get_context", FILTERS)["items"]
        assert found == [saved]
        assert found[0]["metadata"] == DATA["metadata"]
        args = {"context_id": saved["id"], "excerpt_id": saved["excerpts"][0]["id"]}
        assert tool(api, auth, "get_context", args)["excerpt"]["text"] == SOURCE
        url = f"{PATH}/{saved['id']}?excerpt_id={args['excerpt_id']}"
        assert api.get(url, headers=auth).json()["excerpt"]["text"] == SOURCE
        for same_project in (False, True):
            if same_project:
                with engine.begin() as db:
                    db.execute(
                        members.insert().values(
                            user_id="outsider", project_id="demo-shop"
                        )
                    )
            outsider = keys["outsider"]
            assert api.get(url, headers=outsider).status_code == 404
            assert api.get(PATH, params=FILTERS, headers=outsider).json() == {
                "items": []
            }
            assert tool(api, outsider, "get_context", FILTERS) == {"items": []}
            tool(api, outsider, "get_context", args, fail=True)
            tool(api, outsider, "get_context", {"context_id": saved["id"]}, fail=True)


def test_rest_to_mcp_and_revocation(demo):
    engine, keys = demo
    with client() as api:
        auth = keys["ateeksh"]
        saved = api.post(PATH, json=DATA, headers=auth)
        assert saved.status_code == 201
        cid = saved.json()["id"]
        assert tool(api, keys["teammate"], "get_context", {"context_id": cid})[
            "items"
        ] == [saved.json()]
        with engine.begin() as db:
            db.execute(members.delete().where(members.c.user_id == "teammate"))
            db.execute(
                tokens.update()
                .where(tokens.c.user_id == "ateeksh")
                .values(revoked=True)
            )
        assert api.get(f"{PATH}/{cid}", headers=keys["teammate"]).status_code == 404
        for bad in [auth, {}, {"Authorization": "Bearer invalid"}]:
            assert api.get(PATH, headers=bad).status_code == 401
            assert api.post("/mcp", headers=bad).status_code == 401


def test_invalid_shares(demo):
    _, keys = demo
    with client() as api:
        for user, change, status in [
            ("ateeksh", {"author_id": "teammate"}, 422),
            ("ateeksh", {"recipient_id": "outsider"}, 404),
            ("outsider", {}, 404),
            ("ateeksh", {"summary": " "}, 422),
        ]:
            data = DATA | change
            assert api.post(PATH, json=data, headers=keys[user]).status_code == status
            tool(api, keys[user], "share_context", data, fail=True)
        assert api.get(PATH, headers=keys["ateeksh"], params=FILTERS).json() == {
            "items": []
        }


def test_latest_and_cross_context_excerpt(demo):
    _, keys = demo
    with client() as api:
        writer = keys["ateeksh"]
        reader = keys["teammate"]
        first = api.post(PATH, json=DATA, headers=writer).json()
        last = api.post(
            PATH, json=DATA | {"summary": "Update", "excerpts": []}, headers=writer
        ).json()
        api.post(PATH, json=DATA | {"topic": "other"}, headers=writer)
        assert api.get(PATH, params=FILTERS, headers=reader).json()["items"] == [last]
        source = first["excerpts"][0]["id"]
        response = api.get(
            f"{PATH}/{last['id']}", params={"excerpt_id": source}, headers=reader
        )
        assert response.status_code == 404
        assert (
            api.get(PATH, params=FILTERS | {"limit": 51}, headers=reader).status_code
            == 422
        )


def test_rotate_demo(demo, monkeypatch):
    from app import rotate_demo

    engine, previous = demo
    keys = rotate_demo.rotate(engine)
    with client() as api:
        for old in previous.values():
            assert api.get(PATH, headers=old, params=FILTERS).status_code == 401

        def request(key, path, expected, data=None):
            response = api.request(
                "POST" if data else "GET",
                PATH + path,
                headers={"Authorization": f"Bearer {key}"},
                json=data,
            )
            assert response.status_code == expected
            return response.json()

        monkeypatch.setattr(rotate_demo, "request", request)
        rotate_demo.check(keys)


def test_rotation_is_atomic(demo):
    from app.rotate_demo import rotate

    engine, _ = demo
    with engine.begin() as db:
        db.execute(tokens.delete().where(tokens.c.user_id == "outsider"))
    with pytest.raises(RuntimeError, match="rolled back"):
        rotate(engine)
    with engine.connect() as db:
        assert (
            len(db.execute(sa.select(tokens).where(tokens.c.revoked.is_(False))).all())
            == 2
        )


def test_identity_and_project_visibility(demo):
    engine, keys = demo
    with client() as api:
        auth = keys["ateeksh"]
        for name, path, args, expected in [
            ("whoami", "/auth/me", {}, {"user_id": "ateeksh", "client": "claude-code"}),
            ("list_projects", "/projects", {}, {"projects": ["demo-shop"]}),
            (
                "list_members",
                "/projects/demo-shop/members",
                {"project_id": "demo-shop"},
                {"members": ["ateeksh", "teammate"]},
            ),
        ]:
            assert tool(api, auth, name, args) == expected
            assert api.get("/api/v1" + path, headers=auth).json() == expected
            assert api.get("/api/v1" + path).status_code == 401
        with engine.begin() as db:
            db.execute(members.delete().where(members.c.user_id == "ateeksh"))
        for user in ("ateeksh", "outsider"):
            auth = keys[user]
            assert tool(api, auth, "list_projects", {}) == {"projects": []}
            for project in ("demo-shop", "missing"):
                path = f"/api/v1/projects/{project}/members"
                assert api.get(path, headers=auth).status_code == 404
                tool(api, auth, "list_members", {"project_id": project}, fail=True)


def test_private_checkpoint_across_clients(demo):
    from app.database import digest

    engine, keys = demo
    other = {"Authorization": "Bearer second"}
    with engine.begin() as db:
        db.execute(
            tokens.insert().values(
                digest=digest("second"), user_id="ateeksh", client="second"
            )
        )
    project = {"project_id": "demo-shop"}
    data = project | {"topic": "auth", "text": SOURCE}
    with client() as api:
        ref = tool(api, keys["ateeksh"], "create_checkpoint", data)
        tool(api, keys["outsider"], "create_checkpoint", data, fail=True)
        for user in ("teammate", "outsider"):
            assert tool(api, keys[user], "list_checkpoints", project) == {"items": []}
            for action in ("resume_checkpoint", "delete_checkpoint"):
                tool(api, keys[user], action, ref, fail=True)
    with client() as api:
        info = tool(api, other, "list_checkpoints", project)["items"][0]
        assert info["checkpoint_id"] == ref["checkpoint_id"] and "text" not in info
        assert tool(api, other, "resume_checkpoint", ref)["text"] == SOURCE
        tool(api, other, "delete_checkpoint", ref)
        tool(api, keys["ateeksh"], "resume_checkpoint", ref, fail=True)
        ref = tool(api, other, "create_checkpoint", data)
        with engine.begin() as db:
            db.execute(members.delete().where(members.c.user_id == "ateeksh"))
        tool(api, other, "resume_checkpoint", ref, fail=True)


def test_direct_messages_and_replies(demo):
    engine, keys = demo
    project = {"project_id": "demo-shop"}
    data = project | {"recipient_id": "teammate", "text": "Did the tests run?"}
    sender, recipient, other = keys["ateeksh"], keys["teammate"], keys["outsider"]
    with client() as api:
        tool(api, other, "send_message", data, fail=True)
        tool(api, sender, "send_message", data | {"recipient_id": "ateeksh"}, fail=True)
        ref = tool(api, sender, "send_message", data)
        reply = ref | {"text": SOURCE}
        with engine.begin() as db:
            db.execute(
                members.insert().values(user_id="outsider", project_id="demo-shop")
            )
        for who in (sender, other):
            assert tool(api, who, "get_inbox", project) == {"items": []}
            tool(api, who, "reply_to_message", reply, fail=True)
        msg = tool(api, recipient, "get_inbox", project)["items"][0]
        assert msg["id"] == ref["message_id"] and msg["text"] == data["text"]
        tool(api, recipient, "reply_to_message", reply)
        answer = tool(api, sender, "get_inbox", project)["items"][0]
        assert answer["text"] == SOURCE and answer["reply_to"] == msg["id"]
        assert answer["sender_id"] == "teammate"
        with engine.begin() as db:
            db.execute(members.delete().where(members.c.user_id == "teammate"))
        assert tool(api, recipient, "get_inbox", project) == {"items": []}
        tool(api, recipient, "reply_to_message", reply, fail=True)
        tool(
            api,
            sender,
            "reply_to_message",
            {"message_id": answer["id"], "text": "test"},
            fail=True,
        )
