from datetime import UTC, datetime
from typing import Annotated, Self
from uuid import uuid4

import sqlalchemy as sa
from pydantic import BaseModel, ConfigDict, Field, JsonValue, model_validator

from .database import contexts, excerpts, members

Identifier = Annotated[str, Field(pattern=r"^[a-zA-Z0-9_.-]{1,80}$")]
Topic = Annotated[str, Field(min_length=1, max_length=200, pattern=r"\S")]
Excerpt = Annotated[str, Field(min_length=1, max_length=500_000)]
Limit = Annotated[int, Field(ge=1, le=50)]


class Handoff(BaseModel):
    model_config = ConfigDict(extra="forbid")
    project_id: Identifier
    recipient_id: Identifier
    topic: Topic
    summary: str = Field(min_length=1, max_length=100_000, pattern=r"\S")
    metadata: dict[str, JsonValue] = Field(default_factory=dict)
    excerpts: list[Excerpt] = Field(default_factory=list, max_length=50)


class Lookup(BaseModel):
    model_config = ConfigDict(extra="forbid")
    context_id: Identifier | None = None
    project_id: Identifier | None = None
    author_id: Identifier | None = None
    topic: Topic | None = None
    limit: Limit = 1
    excerpt_id: Identifier | None = None

    @model_validator(mode="after")
    def check_mode(self) -> Self:
        if self.context_id:
            if self.project_id or self.author_id or self.topic or self.limit != 1:
                raise ValueError("Use either a context ID or project filters")
        elif not self.project_id or self.excerpt_id:
            raise ValueError(
                "Specify a project or a context ID. Excerpts require a context ID."
            )
        return self


class Unavailable(Exception):
    """Use the same error for missing and inaccessible objects."""


def share(engine, actor, data: Handoff):
    with engine.begin() as db:
        allowed = set(
            db.scalars(
                sa.select(members.c.user_id).where(
                    members.c.project_id == data.project_id,
                    members.c.user_id.in_([actor.user_id, data.recipient_id]),
                )
            )
        )
        if actor.user_id == data.recipient_id or len(allowed) != 2:
            raise Unavailable("Project or recipient unavailable")
        cid = str(uuid4())
        db.execute(
            contexts.insert().values(
                **data.model_dump(exclude={"excerpts"}),
                id=cid,
                author_id=actor.user_id,
                created_at=datetime.now(UTC),
                client=actor.client,
            )
        )
        if data.excerpts:
            db.execute(
                excerpts.insert(),
                [
                    {"id": str(uuid4()), "context_id": cid, "position": i, "text": text}
                    for i, text in enumerate(data.excerpts)
                ],
            )
        return _read(db, actor.user_id, Lookup(context_id=cid))["items"][0]


def get(engine, actor, query: Lookup):
    with engine.connect() as db:
        return _read(db, actor.user_id, query)


def _read(db, user_id, query):
    c = contexts.c
    # Scope to both active project membership and direct participation before limiting.
    stmt = (
        sa.select(contexts)
        .join(members, c.project_id == members.c.project_id)
        .where(
            members.c.user_id == user_id,
            sa.or_(c.author_id == user_id, c.recipient_id == user_id),
        )
    )
    if query.context_id:
        stmt = stmt.where(c.id == query.context_id)
    else:
        stmt = stmt.where(c.project_id == query.project_id)
        if query.author_id:
            stmt = stmt.where(c.author_id == query.author_id)
        if query.topic:
            stmt = stmt.where(c.topic == query.topic)
    rows = db.execute(
        stmt.order_by(c.created_at.desc(), c.id.desc()).limit(query.limit)
    ).mappings()
    items = {r["id"]: dict(r, excerpts=[]) for r in rows}
    for item in items.values():
        item["created_at"] = item["created_at"].isoformat()
    if query.context_id and not items:
        raise Unavailable("Context unavailable")
    e = excerpts.c
    if query.excerpt_id:
        source = (
            db.execute(
                sa.select(e.id, e.context_id, e.text).where(
                    e.context_id == query.context_id, e.id == query.excerpt_id
                )
            )
            .mappings()
            .first()
        )
        if not source:
            raise Unavailable("Excerpt unavailable")
        return {"excerpt": dict(source)}
    if items:
        for src in db.execute(
            sa.select(e.id, e.context_id, e.position)
            .where(e.context_id.in_(items.keys()))
            .order_by(e.position)
        ):
            items[src.context_id]["excerpts"].append(
                {"id": src.id, "position": src.position}
            )
    return {"items": list(items.values())}
