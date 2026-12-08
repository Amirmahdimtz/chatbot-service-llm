"""Small synthetic upload and storage security regressions; no model calls."""
from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

import fitz
import pytest

from src.infrastructure.providers.document.document_processor import (
    DocumentProcessingError, DocumentProcessor,
)
from src.infrastructure.providers.storage.storage_provider import StorageError, StorageProvider


class Config:
    def __init__(self, values=None):
        self.values = values or {}

    def get(self, key, default=None):
        return self.values.get(key, default)


@pytest.mark.parametrize("extension,member", [
    ("docx", "word/document.xml"), ("xlsx", "xl/workbook.xml"),
])
def test_zip_expansion_limit_preserves_error_code(extension, member):
    buffer = BytesIO()
    with ZipFile(buffer, "w", compression=ZIP_DEFLATED) as archive:
        archive.writestr(member, b"A" * 300_000)
    with pytest.raises(DocumentProcessingError, match="^ZIP_LIMIT_EXCEEDED$"):
        DocumentProcessor(Config()).validate(buffer.getvalue(), extension)


def test_invalid_office_archive_remains_invalid():
    with pytest.raises(DocumentProcessingError, match="^INVALID_OFFICE_FILE$"):
        DocumentProcessor(Config()).validate(b"PK-invalid", "docx")


@pytest.mark.parametrize("extension", ["txt", "csv", "json"])
def test_nul_after_prefix_is_rejected(extension):
    with pytest.raises(DocumentProcessingError, match="^INVALID_ENCODING$"):
        DocumentProcessor(Config()).validate(b"a" * 5000 + b"\x00", extension)


def test_upload_byte_limit():
    processor = DocumentProcessor(Config({"ingestion.max_upload_bytes": 1024}))
    with pytest.raises(DocumentProcessingError, match="^DOCUMENT_TOO_LARGE$"):
        processor.validate(b"a" * 1025, "txt")


@pytest.mark.asyncio
@pytest.mark.parametrize("width,height", [(5000, 100), (3000, 3000)])
async def test_pdf_raster_limit_before_allocation(monkeypatch, width, height):
    with fitz.open() as pdf:
        pdf.new_page(width=width, height=height)
        content = pdf.tobytes()

    def unexpected(*args, **kwargs):
        pytest.fail("Oversized raster must not be allocated")

    monkeypatch.setattr(fitz.Page, "get_pixmap", unexpected)
    with pytest.raises(DocumentProcessingError, match="^PDF_RASTER_LIMIT_EXCEEDED$"):
        await DocumentProcessor(Config()).extract_async(content, "pdf")


@pytest.mark.asyncio
async def test_normal_scanned_pdf_still_uses_ocr(monkeypatch):
    import pytesseract

    def recognize(image, **kwargs):
        assert image.size == (1190, 1684)
        return "Synthetic OCR text", "level\tconf\ttext\n5\t92\tSynthetic"

    monkeypatch.setattr(pytesseract, "run_and_get_multiple_output", recognize)
    with fitz.open() as pdf:
        pdf.new_page(width=595, height=842)
        content = pdf.tobytes()
    sections = await DocumentProcessor(Config()).extract_async(content, "pdf")
    assert sections[0].ocr_quality["quality_status"] == "unverified"
    assert sections[0].text == "Synthetic OCR text"


@pytest.mark.asyncio
async def test_storage_path_traversal_rejected(tmp_path):
    root = tmp_path / "storage"
    root.mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_bytes(b"synthetic data")
    storage = StorageProvider(Config({"storage.path": str(root)}))
    for key in ("../outside.txt", str(outside)):
        with pytest.raises(StorageError, match="^INVALID_STORAGE_KEY$"):
            await storage.read_async(key, 1024)
    assert outside.read_bytes() == b"synthetic data"
