# syntax=docker/dockerfile:1

# --- builder: install into a venv ---
FROM python:3.12-slim AS builder
ARG INSTALL_PLAYWRIGHT=false
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY pyproject.toml ./
COPY src ./src
RUN pip install --no-cache-dir --upgrade pip && pip install --no-cache-dir .

# Playwright browsers only when requested (keeps the default image small).
RUN if [ "$INSTALL_PLAYWRIGHT" = "true" ]; then \
      pip install --no-cache-dir playwright && playwright install --with-deps chromium; \
    fi

# --- runtime: non-root ---
FROM python:3.12-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PATH="/opt/venv/bin:$PATH"
WORKDIR /app

RUN useradd --create-home --uid 10001 appuser
COPY --from=builder /opt/venv /opt/venv
COPY --from=builder /app/src ./src
COPY alembic.ini ./
COPY migrations ./migrations

USER appuser
EXPOSE 8000
CMD ["sh", "-c", "alembic upgrade head && uvicorn outreach.api.main:app --host 0.0.0.0 --port 8000"]
