from datetime import UTC, datetime
from uuid import uuid4

import sqlalchemy as sa

from .contexts import Unavailable
from .database import checkpoints, members

c = checkpoints.c


def visible(actor):
    return sa.and_(
        c.owner_id == actor.user_id,
        sa.exists().where(
            members.c.user_id == actor.user_id, members.c.project_id == c.project_id
        ),
    )


def create(engine, actor, project_id, topic, text):
    with engine.begin() as db:
        if not db.scalar(
            sa.select(
                sa.exists().where(
                    members.c.user_id == actor.user_id,
                    members.c.project_id == project_id,
                )
            )
        ):
            raise Unavailable("Project unavailable")
        key = str(uuid4())
        db.execute(
            checkpoints.insert().values(
                id=key,
                project_id=project_id,
                owner_id=actor.user_id,
                client=actor.client,
                topic=topic,
                text=text,
                created_at=datetime.now(UTC),
            )
        )
        return {"checkpoint_id": key}


def recent(engine, actor, project_id, limit):
    query = (
        sa.select(c.id.label("checkpoint_id"), c.topic, c.client, c.created_at)
        .where(visible(actor), c.project_id == project_id)
        .order_by(c.created_at.desc(), c.id.desc())
        .limit(limit)
    )
    with engine.connect() as db:
        return {
            "items": [
                dict(row, created_at=row.created_at.isoformat())
                for row in db.execute(query).mappings()
            ]
        }


def resume(engine, actor, checkpoint_id):
    with engine.connect() as db:
        row = (
            db.execute(
                sa.select(checkpoints).where(visible(actor), c.id == checkpoint_id)
            )
            .mappings()
            .first()
        )
        if not row:
            raise Unavailable("Checkpoint unavailable")
        return dict(row, created_at=row.created_at.isoformat())


def delete(engine, actor, checkpoint_id):
    with engine.begin() as db:
        result = db.execute(
            checkpoints.delete().where(visible(actor), c.id == checkpoint_id)
        )
        if not result.rowcount:
            raise Unavailable("Checkpoint unavailable")
        return {"deleted": checkpoint_id}
