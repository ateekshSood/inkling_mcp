"""Private project checkpoints."""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"


def upgrade():
    op.create_table(
        "checkpoints",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "project_id", sa.String(80), sa.ForeignKey("projects.id"), nullable=False
        ),
        sa.Column("owner_id", sa.String(80), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("client", sa.String(80), nullable=False),
        sa.Column("topic", sa.String(200), nullable=False),
        sa.Column("text", sa.Text, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_checkpoint_owner_project",
        "checkpoints",
        ["owner_id", "project_id", "created_at"],
    )


def downgrade():
    op.drop_table("checkpoints")
