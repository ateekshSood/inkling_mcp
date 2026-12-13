"""Direct messages and replies."""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"


def upgrade():
    op.create_table(
        "messages",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "project_id", sa.String(80), sa.ForeignKey("projects.id"), nullable=False
        ),
        sa.Column(
            "sender_id", sa.String(80), sa.ForeignKey("users.id"), nullable=False
        ),
        sa.Column(
            "recipient_id", sa.String(80), sa.ForeignKey("users.id"), nullable=False
        ),
        sa.Column("reply_to", sa.String(36), sa.ForeignKey("messages.id")),
        sa.Column("text", sa.Text, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_messages_inbox", "messages", ["recipient_id", "project_id", "created_at"]
    )


def downgrade():
    op.drop_table("messages")
