# API image. Runs as a non-root user with dependencies from the lock file (audit X9, X10).
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy \
    URDUSTACK_ENV=production HF_HOME=/app/.cache/huggingface
COPY --from=ghcr.io/astral-sh/uv:0.13 /uv /usr/local/bin/uv

RUN useradd --create-home --uid 10001 app
WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --group ml --no-install-project

COPY app ./app
COPY data/rules ./data/rules
COPY data/lang ./data/lang
COPY data/processed ./data/processed
COPY models ./models
COPY static ./static
RUN mkdir -p /app/data/private /app/.cache && chown -R app:app /app/data/private /app/.cache

USER app
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=300s CMD python -c "import urllib.request,sys;sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health/ready').status==200 else 1)"
CMD ["/app/.venv/bin/uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
