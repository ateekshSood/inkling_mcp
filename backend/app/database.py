import os
from hashlib import sha256

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

schema = sa.MetaData()
users = sa.Table("users", schema, sa.Column("id", sa.String(80), primary_key=True))
projects = sa.Table(
    "projects", schema, sa.Column("id", sa.String(80), primary_key=True)
)
members = sa.Table(
    "project_members",
    schema,
    sa.Column("project_id", sa.ForeignKey("projects.id"), primary_key=True),
    sa.Column("user_id", sa.ForeignKey("users.id"), primary_key=True),
)
tokens = sa.Table(
    "api_tokens",
    schema,
    sa.Column("digest", sa.String(64), primary_key=True),
    sa.Column("user_id", sa.ForeignKey("users.id"), nullable=False),
    sa.Column("client", sa.String(80), nullable=False),
    sa.Column("revoked", sa.Boolean, nullable=False, server_default=sa.false()),
)
contexts = sa.Table(
    "contexts",
    schema,
    sa.Column("id", sa.String(36), primary_key=True),
    sa.Column("project_id", sa.ForeignKey("projects.id"), nullable=False),
    sa.Column("author_id", sa.ForeignKey("users.id"), nullable=False),
    sa.Column("recipient_id", sa.ForeignKey("users.id"), nullable=False),
    sa.Column("client", sa.String(80), nullable=False),
    sa.Column("topic", sa.String(200), nullable=False),
    sa.Column("summary", sa.Text, nullable=False),
    sa.Column("metadata", sa.JSON().with_variant(JSONB, "postgresql"), nullable=False),
    sa.Column(
        "created_at",
        sa.DateTime(timezone=True),
        nullable=False,
        server_default=sa.func.now(),
    ),
    sa.Index("ix_contexts_project_created", "project_id", "created_at"),
)
excerpts = sa.Table(
    "context_excerpts",
    schema,
    sa.Column("id", sa.String(36), primary_key=True),
    sa.Column(
        "context_id", sa.ForeignKey("contexts.id", ondelete="CASCADE"), nullable=False
    ),
    sa.Column("position", sa.Integer, nullable=False),
    sa.Column("text", sa.Text, nullable=False),
    sa.UniqueConstraint("context_id", "position"),
)


def database_url():
    return os.environ.get(
        "DATABASE_URL", "postgresql+psycopg://inkling:inkling@db:5432/inkling"
    )


def digest(token: str):
    return sha256(token.encode()).hexdigest()


def authenticate(engine, token):
    with engine.connect() as db:
        return db.execute(
            sa.select(tokens.c.user_id, tokens.c.client).where(
                tokens.c.digest == digest(token), tokens.c.revoked.is_(False)
            )
        ).one_or_none()


checkpoints = sa.Table(
    "checkpoints",
    schema,
    sa.Column("id", sa.String(36), primary_key=True),
    sa.Column("project_id", sa.ForeignKey("projects.id"), nullable=False),
    sa.Column("owner_id", sa.ForeignKey("users.id"), nullable=False),
    sa.Column("client", sa.String(80), nullable=False),
    sa.Column("topic", sa.String(200), nullable=False),
    sa.Column("text", sa.Text, nullable=False),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    sa.Index("ix_checkpoint_owner_project", "owner_id", "project_id", "created_at"),
)


messages = sa.Table(
    "messages",
    schema,
    sa.Column("id", sa.String(36), primary_key=True),
    sa.Column("project_id", sa.ForeignKey("projects.id"), nullable=False),
    sa.Column("sender_id", sa.ForeignKey("users.id"), nullable=False),
    sa.Column("recipient_id", sa.ForeignKey("users.id"), nullable=False),
    sa.Column("reply_to", sa.ForeignKey("messages.id")),
    sa.Column("text", sa.Text, nullable=False),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    sa.Index("ix_messages_inbox", "recipient_id", "project_id", "created_at"),
)
