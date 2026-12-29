# KhmerOneDigital Storage Service

File upload, metadata listing, download, and deletion service for KhmerOneDigital, scoped by `company_code` from the caller's JWT.

## Endpoints

- `POST /api/v1/storage` — Upload a file (up to 50 MB, safe extension allow-list; requires `storage.upload`).
- `GET /api/v1/storage` — Paginated list of files for the caller's company (requires `storage.view`).
- `GET /api/v1/storage/{id}` — File metadata scoped to the caller's company (requires `storage.view`).
- `GET /api/v1/storage/{id}/download` — Download file with safe `Content-Type` (requires `storage.view`).
- `DELETE /api/v1/storage/{id}` — Delete file record and bytes from disk (requires `storage.delete`).
- `GET /api/v1/internal/storage/...` — Service-to-service endpoints guarded by `X-Internal-API-Key`.
- `GET /health` — Service health check.

## Run locally

```bash
cp .env.example .env
docker compose up -d --build
```

## Run tests

```bash
docker build --target test -t khmeronedigital-storage-test .
docker run --rm khmeronedigital-storage-test
```
