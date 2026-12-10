"""Central application configuration and filesystem paths."""
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_DIR.parent
FRONTEND_DIR = PROJECT_ROOT / "frontend"
UPLOAD_DIR = BACKEND_DIR / "uploads"
DATASET_DIR = PROJECT_ROOT / "dataset"

ALLOWED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".txt", ".csv"}
MAX_FILE_SIZE = 10 * 1024 * 1024
APP_TITLE = "VeriTrust AI"
APP_VERSION = "1.0.0"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
