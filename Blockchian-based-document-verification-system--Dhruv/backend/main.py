"""Backward-compatible application entry point.

Run with: uvicorn main:app --reload
Existing imports such as ``from main import extract_document_details`` remain valid.
"""
from app.main import app
from app.services.document_parser import (
    extract_document_details,
    normalize_field,
    normalize_text,
    roman_to_int,
)
from app.services.document_pipeline import extract_document_text


def extract_text_from_file(file_path):
    """Backward-compatible wrapper around the unified extraction pipeline."""
    try:
        return extract_document_text(file_path).get("raw_text", "")
    except Exception:
        return ""


from app.services.reference_service import detect_reference_status
from app.services.verification_service import build_verification_result

__all__ = [
    "app",
    "extract_text_from_file",
    "extract_document_details",
    "normalize_text",
    "normalize_field",
    "roman_to_int",
    "detect_reference_status",
    "build_verification_result",
]
