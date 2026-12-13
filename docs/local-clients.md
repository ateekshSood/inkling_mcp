# Connect your local coding clients

Start the seeded Compose stack from the Inkling repository. Run
`python3 scripts/connect-local.py` once. This script needs local Docker access.
It registers two random bearer tokens for `ateeksh` and checks both with
`GET /api/v1/auth/me`. Run the clients in this folder in WSL.

| Client | Private workspace file | Client label |
| --- | --- | --- |
| [Claude Code](https://code.claude.com/docs/en/mcp) | `.mcp.json` | claude-code-local |
| [Antigravity CLI](https://antigravity.google/docs/mcp/) | `.agents/mcp_config.json` | antigravity-local |

Restart open clients and review the project server in `/mcp`. Approve
`inkling` at `http://127.0.0.1:8000/mcp` if prompted. Ask each client

> Use Inkling to call whoami, list_projects and list_members for demo-shop.

Both should see the same account and project with different client labels.
An agent can still require approval for individual tool calls.

## What authenticates a request?

The client sends its token in the Authorization header. Inkling hashes the token
with SHA-256 and finds the active database record. That record supplies the user
and client label. A label identifies a credential, and anyone holding a copy
can present it. Missing, unknown and revoked credentials receive HTTP 401.
The application separately checks membership and direct handoff access on reads.
A valid account that cannot read a handoff gets the same response as for a missing ID.

The files are owner-only and Git-ignored, but contain plaintext secrets.
Keep them out of prompts, logs and shared folders. Use only for local development.
The script refuses to overwrite existing configurations.

## Disconnect or switch demo identities

Run `python3 scripts/connect-local.py --disconnect` before removing or changing
the files. This revokes both local credentials and removes the two unchanged
configs. The seed rotation script manages separate credentials.
To simulate two people, reconnect with
`python3 scripts/connect-local.py --as-teammate`. Disconnect and run the
default setup again to return both clients to your account.

Before connecting another machine, provision individual credentials and HTTPS.
Loopback addresses only reach services local to the client.

## Try a private checkpoint

In Claude Code, try this with synthetic text.

> In demo-shop use create_checkpoint with topic "First run" and this exact text "Login unit tests pass. Integration tests are pending." Return the checkpoint ID.

In Antigravity CLI, try the following.

> List my recent demo-shop checkpoints. Show me the topics and ask which one to resume. Use resume_checkpoint for my selection and report exactly what was tested.

Use `delete_checkpoint` with the ID to remove it. These tools save only the
approved text. Access requires the same user and current project membership.

## Try messaging with two identities

Use the teammate setup above. From Claude Code ask Inkling to send a synthetic
question to teammate in demo-shop using `send_message`. In Antigravity, use
`get_inbox` with that project ID. Give `reply_to_message` the incoming
message's `id` as `message_id` and your approved reply. Check Claude Code's
inbox for the answer. The inbox shows the latest 10 by default and accepts a
limit up to 50. There are no automatic notifications or read receipts yet.
