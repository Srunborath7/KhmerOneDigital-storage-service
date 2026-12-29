from io import BytesIO
from pathlib import Path

import pytest

from app.core.exceptions import ValidationError
from app.modules.storage import service as storage_service


@pytest.mark.unit
def test_company_folder_sanitizes_unsafe_characters():
    assert storage_service.company_folder("KOD_01") == "kod_01"
    assert storage_service.company_folder("  My Company! ") == "my-company"
    with pytest.raises(ValidationError):
        storage_service.company_folder("...")


@pytest.mark.unit
def test_served_content_type_uses_allowlist():
    assert storage_service.served_content_type("a/b/doc.pdf") == "application/pdf"
    assert storage_service.served_content_type("a/b/photo.PNG") == "image/png"
    assert storage_service.served_content_type("a/b/evil.html") == "application/octet-stream"
    assert storage_service.served_content_type("a/b/evil.svg") == "application/octet-stream"


@pytest.mark.unit
def test_copy_limited_enforces_max_size(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(storage_service, "MAX_SIZE_BYTES", 10)
    dest = tmp_path / "sub" / "file.txt"
    assert storage_service._copy_limited(BytesIO(b"12345"), dest) == 5
    with pytest.raises(storage_service._FileTooLarge):
        storage_service._copy_limited(BytesIO(b"12345678901"), dest)


@pytest.mark.unit
def test_remove_stored_files_ignores_path_traversal(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(storage_service, "UPLOAD_ROOT", tmp_path)
    outside = tmp_path.parent / "outside.txt"
    outside.write_text("keep")
    try:
        storage_service.remove_stored_files(["../outside.txt"])
        assert outside.exists()
    finally:
        outside.unlink(missing_ok=True)
