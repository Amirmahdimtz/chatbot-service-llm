"""Verify OCR quality report via the existing isolated R06 HTTP lifecycle."""
from __future__ import annotations

import asyncio
import json
import os
import unicodedata
from io import BytesIO
from urllib.parse import urlsplit
from uuid import uuid4

import fitz
import httpx
from PIL import Image, ImageDraw, ImageFont

from src.infrastructure.providers.document.document_processor import DocumentProcessor
from src.infrastructure.scripts.probe_r06_lifecycle import (
    BASE, ProbeError, emit, request, require,
)
from src.infrastructure.utils.config_reader import ConfigReader


LINES = [
    "\u06a9\u062a\u0627\u0628 \u0641\u0627\u0631\u0633\u06cc",
    "\u0627\u06cc\u0646 \u06cc\u06a9 \u0633\u0646\u062f \u0622\u0632\u0645\u0627\u06cc\u0634\u06cc \u0627\u0633\u062a",
    "\u0645\u062f\u062a \u0628\u0631\u0631\u0633\u06cc \u062f\u0631\u062e\u0648\u0627\u0633\u062a \u062f\u0648 \u0631\u0648\u0632 \u06a9\u0627\u0631\u06cc \u0627\u0633\u062a",
]


def normalize(text):
    text = unicodedata.normalize("NFKC", text)
    for old, new in (("\u064a", "\u06cc"), ("\u0643", "\u06a9"), ("\u200e", ""), ("\u200f", "")):
        text = text.replace(old, new)
    return " ".join(text.split())


def fixture(run_id):
    image = Image.new("RGB", (1240, 1754), "white")
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 20)
    painter = ImageDraw.Draw(image)
    for index, line in enumerate(LINES):
        painter.text((1100, 200 + index * 34), line, font=font, fill="black",
                     anchor="ra", direction="rtl", language="fa")
    target = BytesIO()
    image.save(target, format="PNG", dpi=(150, 150))
    with fitz.open() as pdf:
        page = pdf.new_page(width=595, height=842)
        page.insert_image(page.rect, stream=target.getvalue())
        require(not page.get_text().strip(), "FIXTURE_NOT_SCANNED")
        pdf.set_metadata({"title": "Synthetic R06 OCR " + run_id})
        return pdf.tobytes()


def validate_report(quality):
    require(quality["review_required"] is True, "OCR_REVIEW_FLAG")
    require(quality["language"] == "fas+eng", "OCR_LANGUAGE")
    require(quality["quality_status"] in {"low_confidence", "unverified"}, "OCR_CONFIDENCE_UNAVAILABLE")
    require(quality["word_count"] > 0, "OCR_WORD_COUNT")
    require(0 <= quality["mean_confidence"] <= 100, "OCR_CONFIDENCE_RANGE")
    require(0 <= quality["low_confidence_words"] <= quality["word_count"], "OCR_LOW_COUNT")
    require(quality["low_confidence_threshold"] == 70, "OCR_THRESHOLD")
    expected = "low_confidence" if quality["low_confidence_words"] else "unverified"
    require(quality["quality_status"] == expected, "OCR_STATUS_MISMATCH")


async def check_fixture_async(content):
    sections = await DocumentProcessor(ConfigReader()).extract_async(content, "pdf")
    require(len(sections) == 1, "OCR_SECTION_COUNT")
    quality = sections[0].ocr_quality
    require(quality is not None, "OCR_REPORT_MISSING")
    validate_report(quality)
    actual = normalize(sections[0].text)
    matched = [normalize(line) in actual for line in LINES]
    emit(case="persian_fixture", matched_lines=matched, quality=quality)
    require(all(matched), "PERSIAN_FIXTURE_MISMATCH")


def main():
    require(os.environ.get("CHATBOT_R06_LIFECYCLE") == "1", "EXPLICIT_R06_OPT_IN_REQUIRED")
    require(os.environ.get("ENV_TYPE") == "development", "DEVELOPMENT_ONLY")
    require(urlsplit(os.environ.get("CHATBOT_DATABASE_URL", "")).hostname == "postgres", "DATABASE_HOST")
    require(os.environ.get("CHATBOT_QDRANT_URL") == "http://qdrant:6333", "QDRANT_HOST")
    require(os.environ.get("CHATBOT_STORAGE_PATH") == "/app/storage", "STORAGE_PATH")
    token = os.environ.get("CHATBOT_DEV_API_TOKEN", "")
    require(len(token) >= 32, "DEVELOPMENT_TOKEN_REQUIRED")
    run_id = uuid4().hex[:10]
    with httpx.Client(base_url="http://127.0.0.1:8000", trust_env=False,
                      headers={"Authorization": "Bearer " + token},
                      timeout=httpx.Timeout(300, connect=10)) as client:
        before = request(client, "GET", BASE + "/", 200, "existing_r06_scope")
        require(before["next_cursor"] is None and bool(before["items"]), "R06_SCOPE_REQUIRED")
        require(all(doc["title"].startswith("R06-") for doc in before["items"]), "NON_R06_DOCUMENTS")
        require(not any(doc["title"].startswith("R06-OCR-QUALITY-") for doc in before["items"]),
                "OCR_PROBE_ALREADY_REGISTERED")
        prior = {doc["id"]: (doc["version"], doc["status"], doc["checksum"])
                 for doc in before["items"]}
        content = fixture(run_id)
        asyncio.run(check_fixture_async(content))
        doc = request(client, "POST", BASE + "/", 201, "register_scanned_pdf",
                      json={"title": "R06-OCR-QUALITY-" + run_id, "source_type": "pdf",
                            "audience": "public", "language": "fa"})
        doc_id = doc["id"]
        emit(case="registered_ocr_document", document_id=doc_id)
        indexed = request(client, "POST", f"{BASE}/{doc_id}/upload", 200, "upload_scanned_pdf",
                          files={"file": ("synthetic.pdf", content, "application/pdf")})
        require(indexed["status"] == "approved" and indexed["version"] == 1
                and indexed["published"] is False, "OCR_DOCUMENT_STATE")
        meta = indexed["extraction_metadata"]
        require(meta["sections"] == 1 and meta["chunks"] > 0, "OCR_METADATA_COUNTS")
        pages = meta["ocr_pages"]
        require(len(pages) == 1 and pages[0]["page"] == 1, "OCR_PAGE_PROVENANCE")
        validate_report(pages[0])
        stored = request(client, "GET", f"{BASE}/{doc_id}", 200, "persisted_ocr_metadata")
        require(stored["extraction_metadata"] == meta, "OCR_METADATA_PERSISTENCE")
        after = request(client, "GET", BASE + "/", 200, "prior_documents_preserved")
        require(after["next_cursor"] is None, "R06_SCOPE_PAGINATION")
        current = {doc["id"]: (doc["version"], doc["status"], doc["checksum"])
                   for doc in after["items"] if doc["id"] != doc_id}
        require(current == prior, "PRIOR_DOCUMENT_CHANGED")
        emit(case="summary", document_id=doc_id, quality=pages[0],
             previous_documents_preserved=len(prior), passed=True)


if __name__ == "__main__":
    try:
        main()
    except ProbeError as exc:
        emit(case="abort", reason=str(exc))
        raise SystemExit(1)
    except Exception as exc:
        emit(case="abort", reason=type(exc).__name__)
        raise SystemExit(1)
