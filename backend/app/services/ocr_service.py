"""PaddleOCR adapter with enhanced-image fallback and confidence selection."""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any, Dict, Mapping

os.environ.setdefault("FLAGS_use_mkldnn", "0")
os.environ.setdefault("FLAGS_enable_pir_api", "0")

try:
    from paddleocr import PaddleOCR
except Exception:  # pragma: no cover - depends on local OCR installation
    PaddleOCR = None

from app.services.preprocessing import preprocess_image


def _create_ocr_engine():
    if PaddleOCR is None:
        return None
    try:
        return PaddleOCR(lang="en", device="cpu", enable_mkldnn=False)
    except Exception:
        return None


# Keep the module-level name for compatibility with existing demo scripts/tests.
ocr = _create_ocr_engine()


def _as_mapping(value: Any) -> Mapping[str, Any]:
    """Normalize PaddleOCR v2/v3 result wrappers to a mapping."""
    if isinstance(value, Mapping):
        payload = value
    else:
        payload = None
        for attribute in ("json", "res"):
            candidate = getattr(value, attribute, None)
            if candidate is not None:
                if callable(candidate):
                    candidate = candidate()
                if isinstance(candidate, str):
                    try:
                        candidate = json.loads(candidate)
                    except (TypeError, ValueError):
                        continue
                if isinstance(candidate, Mapping):
                    payload = candidate
                    break
        if payload is None:
            raise TypeError("Unsupported PaddleOCR result format")

    # Some PaddleOCR releases wrap the recognition data under `res`.
    nested = payload.get("res")
    if isinstance(nested, Mapping):
        payload = nested
    return payload


def _run_once(engine: Any, image_path: str) -> Dict[str, Any]:
    result = engine.predict(image_path) if hasattr(engine, "predict") else engine.ocr(image_path)
    if not result:
        return {"rec_texts": [], "rec_scores": [], "rec_boxes": []}

    page_result = result[0]
    # PaddleOCR 2.x returns [box, (recognized_text, confidence)] rows;
    # PaddleOCR 3.x returns a structured result object/dictionary.
    if isinstance(page_result, list):
        texts, scores, boxes = [], [], []
        for row in page_result:
            if not isinstance(row, (list, tuple)) or len(row) < 2:
                continue
            recognition = row[1]
            if isinstance(recognition, (list, tuple)) and recognition:
                texts.append(str(recognition[0]).strip())
                if len(recognition) > 1:
                    scores.append(recognition[1])
                boxes.append(row[0])
        return {"rec_texts": texts, "rec_scores": scores, "rec_boxes": boxes}

    page = _as_mapping(page_result)
    texts = page.get("rec_texts") or []
    scores = page.get("rec_scores") or []
    boxes = page.get("rec_boxes") or page.get("dt_polys") or []
    return {
        "rec_texts": [str(item).strip() for item in texts if str(item).strip()],
        "rec_scores": list(scores),
        "rec_boxes": list(boxes),
    }


def _candidate_quality(result: Dict[str, Any]) -> tuple[float, int]:
    scores = []
    for score in result.get("rec_scores", []):
        try:
            scores.append(float(score))
        except (TypeError, ValueError):
            continue
    if scores:
        return sum(scores) / len(scores), sum(len(t) for t in result.get("rec_texts", []))
    # If a PaddleOCR version omits scores, prefer the candidate with more text.
    return 0.0, sum(len(t) for t in result.get("rec_texts", []))


def extract_text(image_path: str) -> Dict[str, Any]:
    """Recognize an image and select the higher-confidence original/enhanced pass."""
    if ocr is None:
        return {
            "rec_texts": [],
            "rec_scores": [],
            "rec_boxes": [],
            "warning": "PaddleOCR is unavailable; image text could not be recognized.",
            "preprocessing_used": False,
        }

    candidates = []
    warnings = []
    try:
        candidates.append(("original", _run_once(ocr, image_path)))
    except Exception as exc:
        warnings.append(f"Original-image OCR failed: {exc}")

    # Keep the enhanced image in a temporary directory so repeated uploads do
    # not leave intermediate files in backend/uploads.
    try:
        with tempfile.TemporaryDirectory(prefix="veritrust_ocr_") as temp_dir:
            enhanced_path = str(Path(temp_dir) / "enhanced.png")
            preprocess_image(image_path, enhanced_path)
            candidates.append(("enhanced", _run_once(ocr, enhanced_path)))
    except Exception as exc:
        warnings.append(f"Enhanced-image OCR unavailable: {exc}")

    if not candidates:
        return {
            "rec_texts": [], "rec_scores": [], "rec_boxes": [],
            "warning": "; ".join(warnings) or "OCR did not return a result.",
            "preprocessing_used": False,
        }

    selected_method, selected = max(candidates, key=lambda item: _candidate_quality(item[1]))
    selected["preprocessing_used"] = selected_method == "enhanced"
    if warnings:
        selected["warning"] = "; ".join(warnings)
    return selected
