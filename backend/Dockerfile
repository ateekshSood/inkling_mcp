FROM python:3.12-slim AS base
COPY --from=ghcr.io/astral-sh/uv:0.9.21 /uv /usr/local/bin/uv
RUN apt-get update && apt-get install -y --no-install-recommends libpq5 \
    && rm -rf /var/lib/apt/lists/* && useradd --create-home inkling
WORKDIR /srv/inkling
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --locked --no-dev --no-install-project
ENV PATH="/srv/inkling/.venv/bin:$PATH" PYTHONDONTWRITEBYTECODE=1
COPY alembic.ini .
COPY migrations migrations
COPY app app
FROM base AS tests
RUN uv sync --locked --no-install-project
COPY tests tests
USER inkling
CMD ["python", "-m", "pytest", "-p", "no:cacheprovider", "-q"]

FROM base AS runtime
USER inkling
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:create_app --factory --host 0.0.0.0 --port 8000"]
