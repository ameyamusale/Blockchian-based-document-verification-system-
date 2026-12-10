from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pytest
from app.services.tampering.integration import analyze_upload
ROOT=Path(__file__).resolve().parents[2]
CASES=[(p,label) for folder,label in [('original','original_like'),('tampered','tampered')] for p in sorted((ROOT/'dataset'/folder).glob('*.pdf'))]
@pytest.mark.parametrize('path,expected',CASES)
def test_dataset_prediction(path,expected):
    result=analyze_upload(path.name,path.read_bytes())
    assert result['prediction']==expected
    assert result['description'] and result['score_calibrated'] is False

def test_dataset_count():
    assert len(CASES)==50
