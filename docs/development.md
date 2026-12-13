# Development

## Rotate demo credentials

If demo tokens are exposed or lost, run `bash scripts/rotate-demo.sh` from the repository root with the seeded Compose stack running. Each invocation revokes the three current demo credentials and writes replacements to a new, owner-only, Git-ignored `backend/.env.demo.*` file. Use the printed file path to update your clients privately. The script then creates one synthetic handoff, verifies exact excerpt retrieval and checks outsider denial via REST. If the API check fails after rotation, the new credentials are already active.

## Tests

Run the PostgreSQL integration suite with a separate disposable database. This Compose project uses a temporary filesystem and publishes no ports.

```bash
docker compose -f compose.test.yml up --build --exit-code-from tests
docker compose -f compose.test.yml down
```

For a faster Linux development check, install uv and system libpq and run the following. The lockfile targets Linux and the backend pins Python 3.12. These in-process tests use temporary SQLite files by default.

```bash
cd backend
uv sync --locked
uv run --locked python -m pytest -q
uv run --locked ruff check app tests migrations
```

## Development workflow

### Branches and releases

Work directly on `main` during solo development. Commit distinct changes separately.
Ateeksh handles pushes. Leave `dev` available and revisit a separate integration
branch when deployment begins.

### Working with coding agents

Use Codex for architecture, permissions, MCP integration, difficult debugging and final review. Give lower-cost models bounded frontend and routine tasks with a file list, FastAPI's OpenAPI contract and acceptance checks. Review changes and run tests before integrating. Once handoffs work, use Inkling to share development context between agents.
