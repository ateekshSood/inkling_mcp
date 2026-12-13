# Inkling

**Shared memory. Connected agents.**

Inkling lets developers share selected coding context, exchange messages and resume work across AI tools. The first users are Ateeksh, who uses Claude Code and Antigravity, and a teammate who uses Antigravity. Today they copy conversations into Discord. The first goal is to replace that manual handoff.

## Continuation point · 2026-12-13

**Current milestone** — The Claude Code to Antigravity CLI handoff passed across a live backend restart. The exact correction survived and the outsider was denied. Persistent local configs now use separate credentials for `ateeksh` on both WSL clients. Direct MCP checks verified identity, membership and a private checkpoint round trip using those credentials. Nine tests passed on SQLite and PostgreSQL 16. The latest migrations added private checkpoints and direct messages with on-demand inboxes and replies through MCP.

**Next session** — Ask how the [hands-on client walkthrough](docs/local-clients.md) went. Keep Ateeksh involved in design decisions. Check existing connections before setup and never print the configuration files. Hosting and a domain are undecided. Keep the local demo private until separate remote credentials, HTTPS and deployment safeguards are ready.

### Earlier handoff plan (completed)

**Status** — The first backend slice implements direct handoffs through REST and MCP, hashed bearer tokens, project membership checks and retrieval of exact approved excerpts. Docker Compose defines the backend and PostgreSQL 16. The dashboard, automated summarization, remote deployment and real client connections remain future work. See [PROMPTS.md](PROMPTS.md) for the original discussion.

**Last verified** — Ateeksh got Docker Desktop working with Ubuntu on WSL 2 and storage on E:. The backend and database ran successfully and the development volume was seeded. All six tests passed in the isolated PostgreSQL 16 Compose suite. The only warning concerned a deprecated OpenTelemetry import. The suite recreated the app in process. A live container restart and real MCP client handoff are still unverified.

**When Ateeksh says “lets continue”** — Briefly recap the Discord copy-paste problem, the Inkling name and the goal of resuming work across clients. Then start the first live handoff below.

1. Check `git status -sb`, `docker compose ps` and the [health endpoint](http://127.0.0.1:8000/health). Docker worked in Ateeksh's Ubuntu terminal even when the Codex sandbox could not access its socket. Keep the existing volume and skip seeding if the demo users are already present.
2. Verify the current [Claude Code](https://code.claude.com/docs/en/mcp) and [Antigravity](https://antigravity.google/docs/mcp/) setup instructions. Start with both clients on the same computer. Use Streamable HTTP at `http://127.0.0.1:8000/mcp` with separate bearer credentials. A teammate on another machine cannot reach this loopback address.
3. In Claude Code as `ateeksh`, call `share_context` with the synthetic [first handoff](#first-handoff-contract) for `teammate` in `demo-shop`. Save the returned context ID and excerpt ID.
4. Run `docker compose restart backend` and wait for health to recover. In Antigravity as `teammate`, use `get_context` to retrieve the same ID and the exact correction. Confirm `outsider` cannot read the handoff or excerpt and receives empty search results.

**Credentials and scope** — The original demo tokens were shared in chat. Ateeksh chose to keep them for disposable local tests. Keep secrets out of chat and Git, and rotate before any remote use. Baseten is a candidate for later optional summarization. No model calls are needed for this milestone. Preserve approved text and critical constraints when evaluating compression.

**Git workflow** — Work on `dev`, keep `main` for production and commit each distinct change separately. The six prior commits through `4859643` were present on both `dev` and `origin/dev` at handoff. Check the current branch and working tree before making changes.

### Agreed direction

| Area | Decision |
| --- | --- |
| Product | Extensible platform for multiple teams, starting with two developers |
| Context fidelity | Preserve the details needed to continue work, even when that requires more tokens |
| Architecture | Modular monolith in one repository with shared application services |
| Backend | Python, FastAPI, MCP for agents and a versioned REST API for the dashboard |
| Storage | PostgreSQL with JSONB, SQLAlchemy 2.0 and Alembic migrations |
| Dashboard | React, TypeScript, Vite, Tailwind CSS, shadcn/ui, TanStack Query and React Router |
| Deployment | Self-hostable with Docker Compose, initially targeting a VPS with Caddy for HTTPS |
| Development | Use lower-cost models for well-defined frontend tasks and Codex for planning, integration and review |

A managed cloud offering remains an option. The hosting provider, model provider, AI spending limits and timing of semantic search are open. The roadmap and detailed interfaces below are proposals.

## Local setup with Docker

From the repository root, start the development stack with Docker Compose. Docker handles Python and PostgreSQL. Alembic applies migrations after the database passes its health check.

```bash
docker compose up --build --wait
docker compose exec backend python -m app.seed
```

Run the seed command **once per fresh volume**. It creates the demo-shop project and prints three randomly generated bearer tokens once. Keep these private. The database stores hashes. Assign the ateeksh and teammate credentials to separate clients. Use outsider for access-denial checks. These local credentials are independent of Baseten. The build excludes .env files and this milestone makes no model calls.

- The [health endpoint](http://127.0.0.1:8000/health) checks database connectivity.
- Use **Authorize** in the [interactive REST docs](http://127.0.0.1:8000/docs) with the sender token. POST the example below, save its ID, then switch to the recipient token and fetch it.
- For Streamable HTTP, connect to `http://127.0.0.1:8000/mcp` with `Authorization: Bearer <token>`. Both clients need access to the same server. The default binding is local to this computer.
- Run `docker compose restart backend` and fetch the same ID again. An unrelated credential should receive 404 by ID and empty search results.
- Stop with `docker compose down`. The named volume retains the database. PostgreSQL has no published host port. The Compose credentials are for local development only.

### Rotate demo credentials

If demo tokens are exposed or lost, run `bash scripts/rotate-demo.sh` from the repository root with the seeded Compose stack running. Each invocation revokes the three current demo credentials and writes replacements to a new, owner-only, Git-ignored `backend/.env.demo.*` file. Use the printed file path to update your clients privately. The script then creates one synthetic handoff, verifies exact excerpt retrieval and checks outsider denial via REST. If the API check fails after rotation, the new credentials are already active.

### Tests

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

## What using Inkling looks like

1. **Share a handoff.** Ateeksh asks Claude Code to share the authentication work with a teammate. The agent sends a summary, relevant Git references, decisions, failed attempts, tests and next steps.
2. **Resume the work.** The teammate asks Antigravity for Ateeksh's latest authentication handoff. It checks the referenced branch and revision against local code before continuing. Uncommitted changes stay on the original machine.
3. **Ask a question.** The teammate sends a question about the refresh endpoint. Ateeksh checks the inbox and replies from Claude Code.
4. **Switch tools privately.** Ateeksh saves an Antigravity checkpoint and resumes it in Claude Code without sharing it with teammates.
5. **Recover a decision.** A developer asks why the team chose PostgreSQL. Inkling returns relevant project records with the current decision and its history.
6. **Manage the workspace.** In a browser, a developer can browse handoffs, invite members and revoke an agent credential.

## Architecture

```text
Claude Code / Antigravity                 Web dashboard / future CLI
           |                                         |
    /mcp (Streamable HTTP)                    /api/v1 (JSON)
           |                                         |
           +--------------- FastAPI -----------------+
                              |
                Identity and access checks
                              |
                   Shared application services
              /              |                 \
      Teams & projects   Context & memory   Messaging & checkpoints
                              |
                         SQLAlchemy
                              |
                    PostgreSQL + JSONB
```

The official MCP Python SDK exposes tools for agents. FastAPI exposes REST endpoints and an OpenAPI contract for the dashboard. Both adapters validate inputs with Pydantic and call the same service methods. For example, `share_context` and `POST /api/v1/contexts` both call the context creation service. The service checks permissions, records the authenticated author and persists the handoff once.

Keep feature modules in one deployable backend. Separate transport code from business rules so future integrations can reuse them.

### Planned repository layout

```text
backend/
  app/
    main.py
    core/           configuration, identity, logging and errors
    database/       SQLAlchemy base and sessions
    mcp/            MCP server and tool adapters
    api/v1/         HTTP routes
    modules/        auth, users, teams, projects, contexts, messaging,
                    checkpoints, knowledge and search
  migrations/       Alembic revisions
  tests/            pytest unit and integration tests
  pyproject.toml
  uv.lock
frontend/
  src/              components, pages, hooks, services and types
docs/               architecture, contracts and implementation tasks
deployment/         Caddy and deployment configuration
docker-compose.yml
```

Add directories as features arrive. Within a feature, keep models, schemas, database queries, services and permission checks together. Use Ruff for linting and formatting and pytest for automated checks.

## First handoff contract

Seed two project members and one unrelated account. Give each a separate test credential. Start with direct sharing to one recipient.

**Create** — `share_context` or `POST /api/v1/contexts`. Require a project, recipient, topic and summary. The remaining fields in this synthetic example are optional.

```json
{
  "project_id": "demo-shop",
  "recipient_id": "teammate",
  "topic": "authentication",
  "summary": "Implemented the login endpoint and cookie handling.",
  "excerpts": ["Correction: Unit tests passed. Integration tests are still pending."],
  "metadata": {
    "git": {"branch": "feat/auth", "commit": "a1b2c3d"},
    "changed_files": ["app/auth/routes.py"],
    "decisions": ["Use HTTP-only cookies"],
    "failed_attempts": ["The first refresh flow issued duplicate requests"],
    "test_results": {"passed": 14, "failed": 0},
    "next_steps": ["Add logout and test token rotation"],
    "tags": ["backend", "jwt"]
  }
}
```

Verify both users belong to the project. Derive the author and connection from authentication. Return a stable context ID and server timestamp. Keep access controls outside user-supplied metadata.

**Retrieve** — `get_context` accepts a context ID or a project with optional author, topic and limit filters. For the latest handoff, use the following input.

```json
{
  "project_id": "demo-shop",
  "author_id": "ateeksh",
  "topic": "authentication",
  "limit": 1
}
```

REST equivalents are `GET /api/v1/contexts/{id}` and `GET /api/v1/contexts` with query parameters. Apply visibility checks before sorting newest first and limiting results. Return the handoff with its source, author and creation time.

When sharing, include only approved, already-redacted strings in `excerpts`. The response contains their IDs and positions. To retrieve one exact string, pass `context_id` and `excerpt_id` together to `get_context` or use `GET /api/v1/contexts/{context_id}?excerpt_id={excerpt_id}`. A missing excerpt list means no original material is available through this handoff. No automatic redaction or compression runs yet.

### Preserve context across handoffs

Treat a short overview as a starting point. Reducing 80,000 tokens to 3,000 says how much text was removed. It says nothing about whether the recipient can continue safely. Use a flexible length and the following proposed safeguards.

1. **Preserve the approved source.** Store the exact excerpts the sender explicitly shared after redaction, with stable IDs and version information. Keep generated summaries separate. If the client only supplies a summary, label it as such. Inkling cannot recover omitted material.
2. **Always include critical details.** Carry forward sender-marked constraints, exact identifiers, failed attempts, test scope, unresolved questions and corrections in the initial response. Copy these fields directly. If they exceed a response limit, explicitly flag an incomplete handoff and provide a way to fetch the remainder before proceeding.
3. **Make claims traceable.** Link decisions and results to specific shared excerpts. Distinguish proposals from confirmed decisions. Allow the recipient to retrieve exact excerpts by ID through `get_context` with the same access checks. Flag unavailable sources and unresolved conflicts.
4. **Avoid cumulative errors.** Generate updates from approved sources and current decisions. Never repeatedly compress a previous summary as the only record. Keep earlier versions subject to retention and deletion rules.

### Acceptance checks

All six integration tests passed in Docker against PostgreSQL 16.16 on 2026-12-12. The tests exercise both interfaces in process and recreate the application against the same database. The live restart and client checks subsequently passed.

- [x] Save a synthetic handoff using the sender's credential and read it with the recipient's credential.
- [x] Restart the backend and retrieve the same ID and content from PostgreSQL.
- [x] Omit a detail from the overview and verify the recipient can still fetch the exact approved excerpt after restart. Deny the same request from the unrelated account.
- [x] Verify an unrelated account cannot retrieve the record by ID or discover it through filters.
- [x] Verify MCP and REST enforce the same permissions, including rejection of forged authors and unauthorized recipients.
- [x] Repeat the handoff from [Claude Code](https://code.claude.com/docs/en/mcp) to [Antigravity](https://antigravity.google/docs/mcp/) using the actual clients.

### Before enabling automatic summarization

Compare a recipient working from the approved source with one using the handoff and excerpt retrieval. Use synthetic sessions with a late correction, a failed approach and a test that was never run. For example, the recipient must know that the unit tests passed, integration tests remain unrun and a later instruction withdrew permission to deploy. Verify the proposed next action and supporting excerpts after several handoffs.

Reject a candidate that drops a required constraint, invents a result or revives a superseded decision in these cases. Fall back to the approved source and structured fields. Measure total tokens including follow-up retrieval only after checking task accuracy.

## Data model and permissions

The initial schema contains users, individual token records, projects, project memberships, contexts and context_excerpts. Each context has one direct recipient. Expand the schema through migrations as collaboration features arrive.

| Area | Proposed tables |
| --- | --- |
| Identity | `users`, `api_tokens` |
| Workspaces | `teams`, `team_members`, `projects`, `project_members` |
| Sharing | `contexts`, `context_recipients` for multiple recipients |
| Conversations | `conversations`, `conversation_members`, `messages`, `message_reads` |
| Memory | `checkpoints`, `decisions`, `knowledge` |
| Activity | `audit_logs` |

Use relational columns for IDs, permissions, visibility, topic, summary, timestamps and common filters. Store varying details such as test results, Git references and plugin data in JSONB.

A user can belong to multiple teams and connect multiple clients. Each team can own multiple projects. Proposed roles are owner, admin, member and viewer. Roles govern allowed actions. Record visibility determines who can read the content.

| Visibility | Intended audience |
| --- | --- |
| Private | Author only, the default for checkpoints |
| Direct | Author and named recipients with project access |
| Project | Authorized project members |
| Team | Authorized team members subject to project restrictions |

## Planned interfaces

### MCP tools

| Area | Tools |
| --- | --- |
| Context | `share_context`, `get_context`, `get_latest_context`, `list_contexts`, `search_context` |
| Messaging | `send_message`, `get_inbox`, `reply_to_message`, `get_conversation`, `mark_as_read` |
| Personal continuity | `create_checkpoint`, `list_checkpoints`, `resume_checkpoint`, `delete_checkpoint` |
| Project memory | `save_decision`, `get_decisions`, `save_knowledge`, `search_knowledge` |
| Workspace | `whoami`, `list_projects`, `get_project`, `list_members` |

### REST API and dashboard

All routes below are relative to `/api/v1`.

| Routes | Dashboard functions |
| --- | --- |
| `/auth/register`, `/auth/login`, `/auth/logout`, `/auth/me` | Account and session management |
| `/tokens`, `/tokens/{id}` | Create, list and revoke agent credentials |
| `/teams`, `/teams/{id}/invite`, `/projects` | Manage workspaces, members and projects |
| `/contexts`, `/contexts/{id}` | Share, browse and inspect handoffs |
| `/conversations`, `/messages` | Inbox, replies and read status |
| `/checkpoints`, `/decisions`, `/knowledge`, `/search` | Resume work and find project history |

Plan a dark-mode dashboard with a workspace switcher, global search, recent activity, unread messages, context details, project settings and MCP connection instructions.

## Search and optional AI

Start with PostgreSQL text search and filters for project, author, branch, topic and date. Preserve sources and mark superseded decisions so older advice can be recognized.

**Existing agents** can write summaries before sharing and interpret retrieved context. The initial backend can store and return records without paying for an additional model call.

**Semantic search** can later use an embedding model to turn text and queries into numeric vectors. The pgvector extension can store these in PostgreSQL and find related records even when wording differs. For example, a search for “login keeps looping” might find “duplicate token refresh requests.” This improves retrieval by meaning. It does not directly increase a language model's generation speed.

**Optional server-side LLM** means Inkling itself calls a language model, potentially through an existing low-cost API. For a dashboard question, Inkling would authenticate the user, retrieve a small set of permitted records, send selected excerpts to the model and return a summary with source links. The application controls database access. A separate model server is unnecessary when using a hosted API.

Before enabling external processing, decide which workspaces permit it, what can leave the server and how to cap spending. Embedding APIs can also receive sensitive text. Keep external processing opt-in.

## Privacy and operational boundaries

- Start with explicit sharing of summaries, selected excerpts, code snippets and debugging reports. MCP alone cannot read private chat histories or reliably wake idle clients. Check inboxes on demand initially.
- Keep sessions private by default. Exclude credentials and environment files. Add secret detection, redaction, request size limits and rate limits.
- Use individual revocable credentials, store token hashes and enforce access checks on both interfaces. Treat retrieved messages as untrusted input. Never automatically execute embedded instructions.
- Use HTTPS remotely. Plan for audit logs, retention controls, deletion and tested backup restoration.

## Deployment

A **virtual private server (VPS)** is a rented virtual computer that stays online when the developers' laptops are off. For a shared instance, run the backend, dashboard and PostgreSQL on one VPS using Docker Compose. Caddy handles HTTPS and routes requests. Keep PostgreSQL private and back up its persistent data separately.

Self-hosting means the team operates its own instance, on rented or owned hardware. A future managed service could run the same code for users who prefer someone else to handle updates and backups. No server has been rented.

## Roadmap

| Phase | Deliverable |
| --- | --- |
| 1. Foundation | FastAPI, PostgreSQL, migrations, authentication, project membership, first MCP and REST handoff, restart and isolation tests |
| 2. Collaboration | Teams, invitations, roles, context history, text search, threads, read receipts and private checkpoints |
| 3. Dashboard | Design system, accounts, projects, context explorer, inbox, checkpoints, tokens and setup instructions |
| 4. Deployment | Docker Compose, domain, HTTPS, backups, monitoring, rate limits, GitHub Actions and a two-person pilot |
| 5. Project memory | Versioned decisions, conventions, searchable knowledge, retention and evaluation of semantic retrieval |
| 6. Extensions | Task assignment, overlapping file warnings, GitHub and Discord integrations, live updates, plugins and supported client hooks |

Consider Redis, workers, live event streams or object storage only when a feature needs them.

## Development workflow

### Branches and releases

- `main` is the production branch. Keep it ready to deploy.
- `dev` is the integration branch for ongoing development.

For a new feature, start from the latest `dev` and open a pull request back into `dev`. For a release, run the PostgreSQL integration suite and review a pull request from `dev` into `main`. Merge production hotfixes back into `dev` so both branches include the fix.

Branch names alone do not enable automatic deployment or enforce reviews.

### Working with coding agents

Use Codex for architecture, permissions, MCP integration, difficult debugging and final review. Give lower-cost models bounded frontend and routine tasks with a file list, FastAPI's OpenAPI contract and acceptance checks. Review changes and run tests before integrating. Once handoffs work, use Inkling to share development context between agents.
