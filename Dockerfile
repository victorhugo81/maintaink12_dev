FROM python:3.13-slim

COPY --from=ghcr.io/astral-sh/uv:0.14.0 /uv /usr/local/bin/uv

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

# Dependencies first, so code changes don't reinstall them
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project --no-cache

COPY . .

# Only the uploads folder is writable by the app user
RUN useradd --create-home --uid 1000 app \
    && mkdir -p application/static/uploads \
    && chown -R app:app application/static/uploads
USER app

EXPOSE 8000
ENTRYPOINT ["/app/docker/entrypoint.sh"]

# Keep ONE worker: every process that calls create_app() starts its own
# APScheduler, so extra workers would run the nightly jobs more than once.
# Use threads to handle more traffic.
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "1", "--threads", "8", "--access-logfile", "-", "main:create_app()"]
