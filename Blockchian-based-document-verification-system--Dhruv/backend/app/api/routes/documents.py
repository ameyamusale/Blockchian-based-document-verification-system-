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
from app.services.blockchain_service import get_document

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

    file_bytes = await file.read()
    if len(file_bytes) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File is too large. Please upload a document under 10 MB.",
        )

    # Use only the basename so a client-supplied path cannot escape uploads/.
    safe_filename = file_name.name
    file_path = UPLOAD_DIR / safe_filename
    file_path.write_bytes(file_bytes)
    file_hash = hashlib.sha256(file_bytes).hexdigest()

    try:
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

    # Preserve the Phase 1 response contract for existing frontend consumers.
    if not document["name"]:
        document["name"] = "Unknown student"
    if not document["roll_number"]:
        document["roll_number"] = "N/A"
    if not document["university"]:
        document["university"] = "Unknown University"
    if document["semester"] is None:
        document["semester"] = "N/A"
    if document["cgpa"] is None:
        document["cgpa"] = 0.0

    result = build_verification_result(document, file_hash, file.filename)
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
    return get_document(document_id)
