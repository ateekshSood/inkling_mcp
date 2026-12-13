import sqlalchemy as sa

from .contexts import Unavailable
from .database import members


def identity(actor):
    return {"user_id": actor.user_id, "client": actor.client}


def list_projects(engine, actor):
    stmt = (
        sa.select(members.c.project_id)
        .where(members.c.user_id == actor.user_id)
        .order_by(members.c.project_id)
    )
    with engine.connect() as db:
        return {"projects": list(db.scalars(stmt))}


def list_members(engine, actor, project_id):
    caller = members.alias()
    stmt = (
        sa.select(members.c.user_id)
        .join(caller, caller.c.project_id == members.c.project_id)
        .where(caller.c.user_id == actor.user_id, caller.c.project_id == project_id)
        .order_by(members.c.user_id)
    )
    with engine.connect() as db:
        users = list(db.scalars(stmt))
    if not users:
        raise Unavailable("Project unavailable")
    return {"members": users}
