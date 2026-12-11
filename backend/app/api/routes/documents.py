"""Document upload, extraction and lookup endpoints."""
import hashlib
import re
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.core.config import ALLOWED_EXTENSIONS, MAX_FILE_SIZE, UPLOAD_DIR
from app.services.document_parser import extract_document_details
from app.services.document_pipeline import extract_document_text
from app.services.field_extractor import extract_fields
from app.services.verification_service import build_verification_result
from tempfile import TemporaryDirectory
from app.services.tampering.integration import analyze_upload

router = APIRouter(tags=["documents"])


@router.post("/upload")
@router.post("/api/upload")
async def upload_document(file: UploadFile = File(...)):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file selected")

    file_name = Path(file.filename)
    if file_name.suffix.lower() not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file type. Please upload a PDF, image, or text file.",
        )

    file_bytes = await file.read(MAX_FILE_SIZE + 1)
    if len(file_bytes) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File is too large. Please upload a document under 10 MB.",
        )

    # Use only the basename so a client-supplied path cannot escape uploads/.
    safe_filename = file_name.name
    file_hash = hashlib.sha256(file_bytes).hexdigest()
    try:
        with TemporaryDirectory() as folder:
            file_path = Path(folder) / safe_filename
            file_path.write_bytes(file_bytes)
            extraction = extract_document_text(file_path)
    except Exception as exc:
        raise HTTPException(
            status_code=422,
            detail=f"Document text extraction failed: {exc}",
        ) from exc

    extracted_text = extraction.get("raw_text", "")
    document = extract_document_details(extracted_text)

    # The same subject extractor is used for native PDF text and OCR tokens.
    field_tokens = extraction.get("rec_texts") or re.findall(r"\S+", extracted_text)
    structured_fields = extract_fields(field_tokens)
    document["subjects"] = structured_fields.get("subjects", [])
    document["total_marks"] = structured_fields.get("total_marks")

    result = build_verification_result(document, file_hash, safe_filename)
    result["tampering"] = analyze_upload(safe_filename, file_bytes)
    result["filename"] = file.filename
    result["message"] = "Document processed successfully"
    result["extraction"] = {
        "method": extraction.get("extraction_method"),
        "warning": extraction.get("warning"),
        "recognized_text_items": len(extraction.get("rec_texts") or []),
        "confidence_scores": extraction.get("rec_scores") or [],
    }
    result["document"]["hash"] = file_hash
    return result



@router.get("/api/document/{document_id}")
def get_document_details(document_id: str):
    from app.services.blockchain_service import lookup
    if not re.fullmatch(r"[0-9a-fA-F]{64}", document_id):
        raise HTTPException(422, "Use a SHA-256 document hash")
    return {"hash": document_id.lower(), **lookup(document_id)}
