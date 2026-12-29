from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest

from app.api.v1.internal.storage import get_service as get_internal_service
from app.api.v1.storage import get_service
from app.core.config import settings
from app.core.enum import AccountRole
from app.main import app
from app.modules.storage import service as storage_service
from app.modules.storage.service import StorageObjectService
from tests.unit.test_security import make_token


class InMemoryStorageRepo:
    def __init__(self):
        self.rows = []
        self.seq = 0

    async def create(self, **kwargs):
        self.seq += 1
        row = SimpleNamespace(
            id=self.seq,
            created_at=datetime.now(timezone.utc),
            **kwargs,
        )
        self.rows.append(row)
        return row

    async def get_scoped(self, id, company_code):
        for r in self.rows:
            if r.id == id and r.company_code == company_code:
                return r
        return None

    async def usage_for_company(self, company_code):
        matching = [r for r in self.rows if r.company_code == company_code]
        return len(matching), sum(r.size_bytes for r in matching)

    def build_filters(self, company_code=None, category=None, **_):
        return {"company_code": company_code, "category": category}

    async def list_paginated(self, page=1, page_size=10, filters=None, order_by=None):
        f = filters or {}
        matching = [
            r for r in self.rows
            if (not f.get("company_code") or r.company_code == f["company_code"])
            and (not f.get("category") or r.category == f["category"])
        ]
        total = len(matching)
        pages = (total + page_size - 1) // page_size if total else 0
        start = (page - 1) * page_size
        return matching[start:start + page_size], total, pages

    async def delete(self, instance):
        self.rows.remove(instance)
        return instance


@pytest.mark.integration
async def test_storage_upload_list_download_delete_and_scoping(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(storage_service, "UPLOAD_ROOT", tmp_path)
    repo = InMemoryStorageRepo()
    app.dependency_overrides[get_service] = lambda: StorageObjectService(repo)
    app.dependency_overrides[get_internal_service] = lambda: StorageObjectService(repo)

    token_a = make_token(
        company_code="COMP_A",
        permissions=["storage.upload", "storage.view", "storage.delete"],
    )
    token_b = make_token(
        company_code="COMP_B",
        permissions=["storage.upload", "storage.view", "storage.delete"],
    )
    token_no_perm = make_token(company_code="COMP_A", permissions=[])

    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            # 1. Missing token -> 401
            r = await client.get("/api/v1/storage")
            assert r.status_code == 401

            # 2. Missing permission -> 403
            r = await client.get(
                "/api/v1/storage",
                headers={"Authorization": f"Bearer {token_no_perm}"},
            )
            assert r.status_code == 403

            # 3. Disallowed extension -> 422
            r = await client.post(
                "/api/v1/storage",
                headers={"Authorization": f"Bearer {token_a}"},
                files={"file": ("evil.html", b"<script>alert(1)</script>", "text/html")},
            )
            assert r.status_code == 422

            # 4. Upload valid file as COMP_A -> HTTP 200 with code 201
            r = await client.post(
                "/api/v1/storage",
                headers={"Authorization": f"Bearer {token_a}"},
                data={"category": "receipt"},
                files={"file": ("invoice.pdf", b"%PDF-1.4 test", "application/pdf")},
            )
            assert r.status_code == 200
            body = r.json()
            assert body["code"] == 201
            file_id = body["data"]["id"]
            assert body["data"]["company_code"] == "COMP_A"
            assert body["data"]["storage_path"].startswith("comp_a/")

            # 5. COMP_B cannot see or download COMP_A's file -> 404
            r = await client.get(
                f"/api/v1/storage/{file_id}",
                headers={"Authorization": f"Bearer {token_b}"},
            )
            assert r.status_code == 404

            r = await client.get(
                f"/api/v1/storage/{file_id}/download",
                headers={"Authorization": f"Bearer {token_b}"},
            )
            assert r.status_code == 404

            # 6. COMP_A can list and download
            r = await client.get(
                "/api/v1/storage",
                headers={"Authorization": f"Bearer {token_a}"},
            )
            assert r.status_code == 200
            assert r.json()["data"]["total_records"] == 1

            r = await client.get(
                f"/api/v1/storage/{file_id}/download",
                headers={"Authorization": f"Bearer {token_a}"},
            )
            assert r.status_code == 200
            assert r.content == b"%PDF-1.4 test"
            assert r.headers["content-type"] == "application/pdf"

            # 7. COMP_A deletes file and bytes are removed from disk
            stored_file = tmp_path / body["data"]["storage_path"]
            assert stored_file.is_file()
            r = await client.delete(
                f"/api/v1/storage/{file_id}",
                headers={"Authorization": f"Bearer {token_a}"},
            )
            assert r.status_code == 200
            assert not stored_file.exists()

            # 8. Internal route requires X-Internal-API-Key
            r = await client.get("/api/v1/internal/storage/by-code/COMP_A/usage")
            assert r.status_code == 401
            r = await client.get(
                "/api/v1/internal/storage/by-code/COMP_A/usage",
                headers={"X-Internal-API-Key": settings.INTERNAL_API_KEY},
            )
            assert r.status_code == 200
            assert r.json()["data"] == {
                "company_code": "COMP_A",
                "total_files": 0,
                "total_bytes": 0,
            }
            r = await client.get("/health")
            assert r.status_code == 200
            assert r.json() == {"status": "ok"}
    finally:
        app.dependency_overrides.clear()


@pytest.mark.integration
async def test_super_admin_bypasses_permission_check():
    token = make_token(role=AccountRole.SUPER_ADMIN, company_code="COMP_A", permissions=[])
    repo = InMemoryStorageRepo()
    app.dependency_overrides[get_service] = lambda: StorageObjectService(repo)
    app.dependency_overrides[get_internal_service] = lambda: StorageObjectService(repo)
    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            r = await client.get(
                "/api/v1/storage",
                headers={"Authorization": f"Bearer {token}"},
            )
            assert r.status_code == 200
    finally:
        app.dependency_overrides.clear()
