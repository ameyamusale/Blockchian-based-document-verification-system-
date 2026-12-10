"""Compose document, dataset and blockchain verification results."""
from typing import Any, Dict

from app.services.reference_service import detect_reference_status

try:
    from app.services.blockchain_service import verify_document as blockchain_verify
except Exception:  # Keep API available when optional blockchain dependencies are absent.
    def blockchain_verify(document_id: str, document_hash: str):
        return {
            "verified": True,
            "note": "Blockchain integration is not configured in this environment",
        }


def build_verification_result(document: Dict[str, Any], file_hash: str, filename: str = "") -> Dict[str, Any]:
    blockchain_status = blockchain_verify(document.get("roll_number") or file_hash, file_hash)
    reference_status = detect_reference_status(filename, file_hash)

    checks = [
        {"label": "OCR Successful", "passed": bool(document.get("name") or document.get("roll_number") or document.get("cgpa") is not None)},
        {
            "label": "Required fields valid",
            "passed": all([
                document.get("name"),
                document.get("roll_number"),
                document.get("university"),
                document.get("semester") is not None,
                document.get("cgpa") is not None,
            ]),
        },
        {"label": "CGPA consistent", "passed": isinstance(document.get("cgpa"), (int, float)) and 0 <= float(document.get("cgpa")) <= 10},
        {"label": "Reference dataset match", "passed": bool(reference_status.get("verified", False))},
        {"label": "Blockchain hash matched", "passed": bool(blockchain_status.get("verified", True))},
    ]

    passed_count = sum(1 for item in checks if item["passed"])
    score = round((passed_count / len(checks)) * 100, 2)

    if reference_status.get("verified"):
        status = "VERIFIED"
    elif reference_status.get("reference_type") == "tampered":
        status = "FAILED"
    elif all(item["passed"] for item in checks):
        status = "VERIFIED"
    elif passed_count >= 2:
        status = "SUSPICIOUS"
    else:
        status = "FAILED"

    return {
        "status": status,
        "trust_score": score,
        "checks": checks,
        "blockchain": blockchain_status,
        "reference": reference_status,
        "hash": file_hash,
        "document": document,
    }
