"""Reference-dataset matching for uploaded documents."""
import hashlib
from pathlib import Path
from typing import Any, Dict

from app.core.config import DATASET_DIR


def detect_reference_status(filename: str, file_hash: str) -> Dict[str, Any]:
    dataset_root = DATASET_DIR
    original_dir = dataset_root / "original"
    tampered_dir = dataset_root / "tampered"

    for label, directory in [("original", original_dir), ("tampered", tampered_dir)]:
        candidate = directory / filename
        if not candidate.exists():
            continue
        known_hash = hashlib.sha256(candidate.read_bytes()).hexdigest()
        if known_hash == file_hash:
            return {"matches_reference": True, "reference_type": label, "verified": label == "original"}
        return {"matches_reference": False, "reference_type": label, "verified": False}

    for directory in [original_dir, tampered_dir]:
        for file in directory.iterdir():
            if file.is_file():
                known_hash = hashlib.sha256(file.read_bytes()).hexdigest()
                if known_hash == file_hash:
                    return {"matches_reference": True, "reference_type": "original" if directory == original_dir else "tampered", "verified": directory == original_dir}

    return {"matches_reference": False, "reference_type": None, "verified": False}
