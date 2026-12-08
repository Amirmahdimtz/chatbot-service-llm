"""Synthetic R06 HTTP probe. Run ONLY inside a fresh r06-lifecycle app container.
No deletes, publication grants, shared-runtime changes or generation calls.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import tempfile
import time
from io import BytesIO
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4, UUID

import fitz
import httpx
from docx import Document
from openpyxl import Workbook

BASE = "/api/v1/knowledge"


class ProbeError(RuntimeError):
    pass


def require(condition, label):
    if not condition:
        raise ProbeError(label)


def fixtures(run_id):
    topics = {
        "txt": '\u062f\u0631\u062e\u0648\u0627\u0633\u062a \u0645\u0631\u062e\u0635\u06cc \u0633\u0627\u0644\u0627\u0646\u0647 \u0628\u0627\u06cc\u062f \u062f\u0648 \u0631\u0648\u0632 \u06a9\u0627\u0631\u06cc \u0642\u0628\u0644 \u0627\u0632 \u0634\u0631\u0648\u0639 \u062b\u0628\u062a \u0634\u0648\u062f.',
        "pdf": "Astronomy telescope maintenance occurs each Monday.",
        "doc": "Legacy library inventory uses a purple catalogue.",
        "docx": "Botany greenhouse watering occurs every Thursday.",
        "json": "Warehouse inventory contains seventeen synthetic boxes.",
        "csv": "Railway inspection uses a yellow checklist.",
        "xlsx": "Chemistry laboratory schedule begins at nine.",
    }
    markers = {kind: f"r06{run_id}{kind}" for kind in topics}
    texts = {kind: f"{topics[kind]} {markers[kind]}" for kind in topics}
    word = Document()
    word.add_paragraph(texts["docx"])
    word_io = BytesIO()
    word.save(word_io)
    book = Workbook()
    book.active.title = "Synthetic"
    book.active.append(["description"])
    book.active.append([texts["xlsx"]])
    book_io = BytesIO()
    book.save(book_io)
    book.close()
    with fitz.open() as pdf:
        page = pdf.new_page()
        page.insert_text((45, 65), texts["pdf"], fontsize=10)
        pdf_bytes = pdf.tobytes()
    with tempfile.TemporaryDirectory() as directory:
        folder = Path(directory)
        source = folder / "legacy.docx"
        legacy = Document()
        legacy.add_paragraph(texts["doc"])
        legacy.save(source)
        conversion = subprocess.run(
            ["libreoffice", "-env:UserInstallation=" + (folder / "profile").as_uri(),
             "--headless", "--convert-to", "doc", "--outdir", directory, str(source)],
            capture_output=True, timeout=120, check=False,
        )
        target = folder / "legacy.doc"
        require(conversion.returncode == 0 and target.is_file(), "DOC_FIXTURE_CONVERSION_FAILED")
        doc_bytes = target.read_bytes()
        require(doc_bytes.startswith(bytes.fromhex("D0CF11E0A1B11AE1")), "DOC_FIXTURE_SIGNATURE")
    data = {
        "txt": texts["txt"].encode("utf-8"),
        "pdf": pdf_bytes,
        "doc": doc_bytes,
        "docx": word_io.getvalue(),
        "json": json.dumps({"description": texts["json"]}).encode("utf-8"),
        "csv": ("description\n" + texts["csv"] + "\n").encode("utf-8"),
        "xlsx": book_io.getvalue(),
    }
    return {kind: (data[kind], markers[kind], texts[kind]) for kind in topics}


def emit(**row):
    print(json.dumps(row, ensure_ascii=True), flush=True)


def request(client, method, path, expected, label, **kwargs):
    started = time.perf_counter()
    response = client.request(method, path, **kwargs)
    emit(case=label, http=response.status_code, expected=expected,
         elapsed_ms=round((time.perf_counter() - started) * 1000, 2))
    require(response.status_code == expected, f"{label}: unexpected HTTP status")
    if expected >= 400:
        return None
    return response.json()


def register(client, run_id, kind, suffix="", audience="public", expected=201):
    return request(client, "POST", BASE + "/", expected, f"register_{kind}{suffix}",
                   json={"title": f"R06-{run_id}-{kind}{suffix}", "source_type": kind,
                         "audience": audience, "language": "fa" if kind == "txt" else "en"})


def upload(client, doc_id, kind, content, action="upload", expected=200, label=None):
    return request(client, "POST", f"{BASE}/{doc_id}/{action}", expected,
                   label or f"{action}_{kind}",
                   files={"file": (f"synthetic.{kind}", content, "application/octet-stream")})


def check_approved(doc, doc_id, kind, content, version, *, allow_processing_error=False):
    require(doc["id"] == doc_id and doc["source_type"] == kind, "DOCUMENT_ID_OR_TYPE")
    require(doc["status"] == "approved" and doc["version"] == version, "APPROVED_VERSION")
    require(doc["audience"] == "public" and doc["published"] is False, "PUBLICATION_STATE")
    require(doc["processing_state"] is False, "PROCESSING_STATE")
    if not allow_processing_error:
        require(doc["processing_error"] is None, "PROCESSING_ERROR")
    require(doc["checksum"] == hashlib.sha256(content).hexdigest(), "CHECKSUM_MISMATCH")
    require(bool(doc["embedding_model_version"]), "EMBEDDING_MODEL_VERSION_MISSING")
    meta = doc["extraction_metadata"]
    require(isinstance(meta, dict) and meta.get("sections", 0) > 0 and meta.get("chunks", 0) > 0,
            "EXTRACTION_METADATA_MISSING")
    emit(case="approved_metadata", document_id=doc_id, kind=kind, version=version,
         sections=meta["sections"], chunks=meta["chunks"], checksum=doc["checksum"],
         embedding_model_version=doc["embedding_model_version"])


def search(client, doc_id, version, query, marker):
    result = request(client, "POST", BASE + "/search", 200, f"search_v{version}", json={"query": query})
    hits = result["items"]
    own = [item for item in hits if item["document_id"] == doc_id]
    require(all(item["version"] == version for item in own), "STALE_VERSION_RETURNED")
    matching = [item for item in own if marker in item["text"]]
    emit(case="retrieval_target", document_id=doc_id, version=version,
         hits=len(hits), matching_hits=len(matching), passed=bool(matching))
    if matching:
        for item in matching:
            UUID(item["chunk_id"])
            require(isinstance(item["source_location"], dict) and bool(item["source_location"]),
                    "CITATION_LOCATION_MISSING")
    return bool(matching)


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
        initial = request(client, "GET", BASE + "/", 200, "empty_scope")
        require(initial["items"] == [] and initial["next_cursor"] is None, "NONEMPTY_SCOPE_ABORT")
        docs = fixtures(run_id)  # All fixture creation precedes any persistent writes.
        emit(case="fixtures", formats=list(docs), run_id=run_id)
        ids = {}
        for kind, (content, marker, query) in docs.items():
            registered = register(client, run_id, kind)
            doc_id = str(UUID(registered["id"]))
            require(registered["status"] == "registered" and registered["version"] == 1, "REGISTERED_STATE")
            check_approved(upload(client, doc_id, kind, content), doc_id, kind, content, 1)
            ids[kind] = doc_id
        retrieval = []
        for kind, (_, marker, query) in docs.items():
            retrieval.append(search(client, ids[kind], 1, query, marker))
        doc_id = ids["txt"]
        original = docs["txt"][0]
        upload(client, doc_id, "txt", original, action="replace", expected=409, label="same_content_conflict")
        request(client, "POST", f"{BASE}/{doc_id}/publish", 403, "publish_without_permission")
        request(client, "POST", f"{BASE}/{doc_id}/retry", 409, "retry_without_pending")
        upload(client, doc_id, "txt", b"\xff\xfe\xff", action="replace", expected=422, label="invalid_replacement")
        check_approved(request(client, "GET", f"{BASE}/{doc_id}", 200, "old_version_preserved"),
                       doc_id, "txt", original, 1, allow_processing_error=True)
        retrieval.append(search(client, doc_id, 1, docs["txt"][2], docs["txt"][1]))
        new_marker = f"r06{run_id}replacement"
        new_query = '\u062f\u0631\u062e\u0648\u0627\u0633\u062a \u0645\u0631\u062e\u0635\u06cc \u0633\u0627\u0644\u0627\u0646\u0647 \u0628\u0627\u06cc\u062f \u067e\u0646\u062c \u0631\u0648\u0632 \u06a9\u0627\u0631\u06cc \u0642\u0628\u0644 \u0627\u0632 \u0634\u0631\u0648\u0639 \u062b\u0628\u062a \u0634\u0648\u062f.' + " " + new_marker
        replacement = new_query.encode("utf-8")
        check_approved(upload(client, doc_id, "txt", replacement, action="replace"),
                       doc_id, "txt", replacement, 2)
        retrieval.append(search(client, doc_id, 2, new_query, new_marker))
        check_approved(request(client, "POST", f"{BASE}/{doc_id}/reindex", 200, "reindex"),
                       doc_id, "txt", replacement, 3)
        retrieval.append(search(client, doc_id, 3, new_query, new_marker))
        duplicate = register(client, run_id, "txt", "-duplicate")
        upload(client, duplicate["id"], "txt", replacement, expected=409, label="duplicate_content")
        invalid = register(client, run_id, "pdf", "-invalid")
        upload(client, invalid["id"], "pdf", b"not a PDF", expected=422, label="invalid_pdf")
        rejected = request(client, "GET", f"{BASE}/{invalid['id']}", 200, "invalid_pdf_state")
        require(rejected["status"] != "approved" and rejected["checksum"] is None, "INVALID_FILE_INDEXED")
        register(client, run_id, "txt", "-internal", audience="internal", expected=403)
        emit(case="summary", ingestion_passed=7, retrieval_passed=sum(retrieval),
             retrieval_total=len(retrieval), txt_version=3,
             negative_controls="passed", publish_positive="not_run",
             retry_recovery_positive="not_run", passed=all(retrieval))
        return 0 if all(retrieval) else 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except ProbeError as exc:
        emit(case="abort", reason=str(exc))
        raise SystemExit(1)
    except Exception as exc:
        # Avoid dumping headers, connection strings, or response bodies.
        emit(case="abort", reason=type(exc).__name__)
        raise SystemExit(1)
