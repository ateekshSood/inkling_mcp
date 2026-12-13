"""Create or revoke workspace-only MCP connections for the seeded Docker stack."""

import argparse
import hashlib
import json
import os
import secrets
import subprocess
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
URL = "http://127.0.0.1:8000"
CLAUDE = ROOT / ".mcp.json"
AGY = ROOT / ".agents/mcp_config.json"


def database(action, records):
    code = """
import json,sys,sqlalchemy as sa
from app.database import database_url,tokens
records=json.load(sys.stdin)
with sa.create_engine(database_url(),hide_parameters=True).begin() as db:
    if sys.argv[1]=='connect':
        db.execute(tokens.insert(), records)
    else:
        for record in records:
            db.execute(tokens.update().where(tokens.c.digest==record['digest'],
                tokens.c.client==record['client']).values(revoked=True))
"""
    subprocess.run(
        ["docker", "compose", "exec", "-T", "backend", "python", "-c", code, action],
        input=json.dumps(records),
        text=True,
        check=True,
        cwd=ROOT,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--disconnect", action="store_true")
    parser.add_argument("--as-teammate", action="store_true")
    args = parser.parse_args()
    os.umask(0o077)
    configs = {}
    records = []
    for path, user, client in [
        (CLAUDE, "ateeksh", "claude-code-local"),
        (AGY, "teammate" if args.as_teammate else "ateeksh", "antigravity-local"),
    ]:
        if path.is_symlink() or path.parent.is_symlink():
            raise SystemExit("Refusing symlinked configuration paths")
        subprocess.run(["git", "check-ignore", "-q", str(path)], cwd=ROOT, check=True)
        if args.disconnect:
            config = json.loads(path.read_text())
            if set(config) != {"mcpServers"} or set(config["mcpServers"]) != {
                "inkling"
            }:
                raise SystemExit("Configuration changed. Keep existing servers intact.")
            entry = config["mcpServers"]["inkling"]
            key = entry["headers"]["Authorization"].removeprefix("Bearer ")
        else:
            if path.exists():
                raise SystemExit(f"Keeping existing {path}. No credentials created.")
            key = secrets.token_urlsafe(32)
        entry = (
            {"url": URL + "/mcp", "type": "http"}
            if path == CLAUDE
            else {"serverUrl": URL + "/mcp"}
        )
        entry["headers"] = {"Authorization": "Bearer " + key}
        configs[path] = {"mcpServers": {"inkling": entry}}
        if args.disconnect and config != configs[path]:
            raise SystemExit("Configuration changed. Refusing to delete.")
        records.append(
            {
                "user_id": user,
                "client": client,
                "digest": hashlib.sha256(key.encode()).hexdigest(),
            }
        )
    if args.disconnect:
        database("disconnect", records)
        for path in configs:
            path.unlink()
        return
    created = []
    try:
        for path, config in configs.items():
            path.parent.mkdir(exist_ok=True)
            with path.open("x") as stream:
                created.append(path)
                json.dump(config, stream, indent=2)
        database("connect", records)
        for config, record in zip(configs.values(), records, strict=True):
            headers = config["mcpServers"]["inkling"]["headers"]
            with urlopen(
                Request(URL + "/api/v1/auth/me", headers=headers), timeout=5
            ) as response:
                actual = json.load(response)
            if actual != {k: record[k] for k in ("user_id", "client")}:
                raise RuntimeError("Unexpected identity")
            print(actual)
    except BaseException:
        if len(created) == 2:
            database("disconnect", records)
        for path in created:
            path.unlink()
        raise


if __name__ == "__main__":
    main()
