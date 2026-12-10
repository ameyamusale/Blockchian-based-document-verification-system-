"""Unified text extraction pipeline for VeriTrust AI documents."""
from __future__ import annotations

import re
import tempfile
from pathlib import Path
from typing import Any, Dict, List

from app.services.ocr_service import extract_text as run_ocr
from app.services.preprocessing import pdf_to_images

TEXT_EXTENSIONS = {".txt", ".csv"}
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff"}


def _join_tokens(tokens: List[str]) -> str:
    return "\n".join(str(token).strip() for token in tokens if str(token).strip())


def _ocr_images(image_paths: List[str]) -> Dict[str, Any]:
    all_texts: List[str] = []
    all_scores: List[float] = []
    warnings: List[str] = []

    for image_path in image_paths:
        result = run_ocr(image_path)
        all_texts.extend(result.get("rec_texts", []) or [])
        all_scores.extend(result.get("rec_scores", []) or [])
        if result.get("warning"):
            warnings.append(str(result["warning"]))

    return {
        "rec_texts": all_texts,
        "rec_scores": all_scores,
        "raw_text": _join_tokens(all_texts),
        "warning": "; ".join(warnings) if warnings else None,
    }


def extract_document_text(file_path: str | Path) -> Dict[str, Any]:
    """Extract text from PDF, image, TXT or CSV through a single interface.

    Native PDF text extraction is preferred. Scanned PDFs fall back to
    PDF-to-image conversion followed by PaddleOCR.
    """
    path = Path(file_path)
    suffix = path.suffix.lower()

    if suffix in TEXT_EXTENSIONS:
        raw_text = path.read_text(encoding="utf-8", errors="replace")
        return {
            "raw_text": raw_text,
            "rec_texts": [line.strip() for line in raw_text.splitlines() if line.strip()],
            "rec_scores": [],
            "extraction_method": "plain_text",
            "warning": None,
        }

    if suffix == ".pdf":
        try:
            from pypdf import PdfReader
            reader = PdfReader(str(path))
            pages = [(page.extract_text() or "") for page in reader.pages]
            native_text = "\n".join(pages).strip()
        except Exception:
            native_text = ""

        if native_text:
            return {
                "raw_text": native_text,
                "rec_texts": [line.strip() for line in native_text.splitlines() if line.strip()],
                "rec_scores": [],
                "extraction_method": "pdf_text",
                "warning": None,
            }

        # No embedded text: treat it as a scanned PDF.
        with tempfile.TemporaryDirectory(prefix="veritrust_pdf_") as temp_dir:
            image_paths = pdf_to_images(str(path), output_dir=temp_dir)
            ocr_result = _ocr_images(image_paths)
        return {
            **ocr_result,
            "extraction_method": "paddleocr_pdf",
        }

    if suffix in IMAGE_EXTENSIONS:
        ocr_result = _ocr_images([str(path)])
        return {
            **ocr_result,
            "extraction_method": "paddleocr_image",
        }

    raise ValueError(f"Unsupported document type: {suffix or 'unknown'}")
