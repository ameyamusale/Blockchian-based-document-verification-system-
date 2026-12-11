"""Optional PDF forensic analysis, independent of verification verdict."""
import logging
from pathlib import Path
from .detector import predict, ModelUnavailable
from .features import UnsupportedPDF

logger = logging.getLogger(__name__)

def analyze_upload(filename: str, data: bytes) -> dict:
    if Path(filename).suffix.lower() != '.pdf':
        return {'status': 'unsupported', 'prediction': None, 'reason': 'PDF forensic analysis only', 'description': 'AI forensic analysis supports PDFs only; existing verification is independent.'}
    try:
        return predict(data)
    except UnsupportedPDF:
        return {'status': 'unsupported', 'prediction': None, 'reason': 'PDF unsupported by forensic extractor', 'description': 'This PDF cannot be analyzed by the current forensic extractor.'}
    except ModelUnavailable:
        return {'status': 'unavailable', 'prediction': None, 'reason': 'Model unavailable', 'description': 'The trained model is unavailable or incompatible; no AI prediction was made.'}
    except Exception:
        logger.exception('Optional forensic analysis failed')
        return {'status': 'unavailable', 'prediction': None, 'reason': 'Forensic analysis failed', 'description': 'AI analysis could not be completed; no prediction was made.'}
