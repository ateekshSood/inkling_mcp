# Inkling

Inkling lets you save a private checkpoint in Claude Code and resume it in
Antigravity. You can also share selected context with a teammate, retrieve
exact excerpts and exchange direct messages through MCP.

## Run locally

Start the FastAPI backend and PostgreSQL 16 with Docker Compose.

```bash
docker compose up -d --build --wait
```

**Only on a fresh database**, create the demo project and users. Save the
printed bearer tokens privately. They appear only once.

```bash
docker compose exec backend python -m app.seed
```

To connect Claude Code and Antigravity CLI in this workspace, run
`python3 scripts/connect-local.py` once. Both clients use the same demo account
with separate credentials. Restart the clients and try the [checkpoint walkthrough](docs/local-clients.md).

- **MCP** runs at `http://127.0.0.1:8000/mcp` on this computer only.
- [Health](http://127.0.0.1:8000/health) checks database connectivity.
- [REST API docs](http://127.0.0.1:8000/docs) let you try authenticated requests.

Stop with `docker compose down`. The database volume persists. Keep demo
credentials local and use synthetic data.

## Development

See the [test and credential guide](docs/development.md) and
[architecture and roadmap](docs/design.md).

## Continuation point

On “lets continue”, retrieve the private `demo-shop` checkpoint titled
`Inkling wrap-up 2026-12-13` via `list_checkpoints` and `resume_checkpoint`.
Use the [local copy](docs/continuation.md) if offline. Resume item 5.
