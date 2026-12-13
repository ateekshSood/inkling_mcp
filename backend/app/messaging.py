from datetime import UTC, datetime
from uuid import uuid4

import sqlalchemy as sa

from .contexts import Unavailable
from .database import members, messages

c = messages.c


def _deliver(db, sender, project, recipient, text, reply_to=None):
    users = db.scalars(
        sa.select(members.c.user_id).where(
            members.c.project_id == project,
            members.c.user_id.in_([sender, recipient]),
        )
    ).all()
    if len(users) != 2:
        raise Unavailable("Project or recipient unavailable")
    key = str(uuid4())
    db.execute(
        messages.insert().values(
            id=key,
            project_id=project,
            sender_id=sender,
            recipient_id=recipient,
            text=text,
            reply_to=reply_to,
            created_at=datetime.now(UTC),
        )
    )
    return {"message_id": key}


def send(engine, actor, project_id, recipient_id, text):
    with engine.begin() as db:
        return _deliver(db, actor.user_id, project_id, recipient_id, text)


def _incoming(actor):
    return (
        sa.select(messages)
        .join(members, members.c.project_id == c.project_id)
        .where(members.c.user_id == actor.user_id, c.recipient_id == actor.user_id)
    )


def reply(engine, actor, message_id, text):
    with engine.begin() as db:
        original = db.execute(_incoming(actor).where(c.id == message_id)).first()
        if not original:
            raise Unavailable("Message unavailable")
        return _deliver(
            db, actor.user_id, original.project_id, original.sender_id, text, message_id
        )


def inbox(engine, actor, project_id, limit):
    query = (
        _incoming(actor)
        .where(c.project_id == project_id)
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
