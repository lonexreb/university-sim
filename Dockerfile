FROM python:3.12-slim

WORKDIR /app

COPY pyproject.toml .
COPY src/ src/
COPY config/ config/
COPY scripts/ scripts/

RUN pip install --no-cache-dir -e ".[web]"

RUN mkdir -p results/workspaces

ENV PORT=8000

EXPOSE 8000

CMD uvicorn src.api.main:app --host 0.0.0.0 --port ${PORT:-8000}
