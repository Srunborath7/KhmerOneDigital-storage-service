FROM python:3.12-slim AS base

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

RUN useradd --create-home --uid 1000 appuser && \
    mkdir -p /app/uploads && \
    chown -R appuser:appuser /app/uploads


FROM base AS test
COPY . .
RUN chown -R appuser:appuser /app
USER appuser
CMD ["python", "-m", "pytest", "-q"]


FROM base AS prod
COPY alembic.ini .
COPY migrations ./migrations
COPY app ./app
USER appuser
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
