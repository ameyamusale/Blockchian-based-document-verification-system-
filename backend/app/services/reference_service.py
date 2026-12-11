"""Resolve known labels from exact PDF bytes, independent of upload name."""
import hashlib
import json
from functools import lru_cache
from pathlib import Path
from app.core.config import DATASET_DIR

@lru_cache(maxsize=1)
def reference_index():
    manifest = Path(__file__).resolve().parents[2] / "ml/reference_hashes.json"
    index = json.loads(manifest.read_text())
    for label in ("original", "tampered"):
        for sample in (DATASET_DIR / label).glob("*.pdf"):
            digest = hashlib.sha256(sample.read_bytes()).hexdigest()
            if index.setdefault(digest, label) != label:
                raise ValueError("Conflicting reference labels")
    return index

def detect_reference_status(filename: str, file_hash: str):
    label = reference_index().get(file_hash)
    return {"matches_reference": label is not None, "reference_type": label,
            "verified": label == "original"}
