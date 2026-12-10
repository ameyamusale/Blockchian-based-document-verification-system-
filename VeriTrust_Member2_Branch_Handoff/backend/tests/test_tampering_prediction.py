import sys
from pathlib import Path
import math
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'backend'))
from app.services.tampering import detector
from app.api.routes.tampering import router
app = FastAPI(); app.include_router(router)
client = TestClient(app)

@pytest.mark.parametrize('path', sorted((ROOT/'dataset').glob('*/*.pdf')))
def test_explanation(path):
    result = detector.predict(path.read_bytes())
    e = result['explanation']
    assert len(e['contributions']) == 12
    assert math.isclose(e['intercept']+sum(r['log_odds_contribution'] for r in e['contributions']), e['log_odds'], abs_tol=1e-9)
    assert math.isclose(result['tampering_score'], 1/(1+math.exp(-e['log_odds'])), abs_tol=1e-9)
    assert result['prediction'] in ('original_like','tampered')
    assert result['score_calibrated'] is False

@pytest.mark.parametrize('folder', ['original','tampered'])
def test_api(folder):
    p=next((ROOT/'dataset'/folder).glob('*.pdf'))
    r=client.post('/api/tampering/predict',files={'file':('renamed.pdf',p.read_bytes(),'application/pdf')})
    assert r.status_code==200
    assert r.json()==detector.predict(p.read_bytes())

def test_invalid():
    assert client.post('/api/tampering/predict',files={'file':('bad.pdf',b'bad')}).status_code==422

def test_missing_model(monkeypatch):
    detector.load_model.cache_clear()
    monkeypatch.setattr(detector,'MODEL_PATH',ROOT/'missing.joblib')
    p=next((ROOT/'dataset/original').glob('*.pdf'))
    assert client.post('/api/tampering/predict',files={'file':('x.pdf',p.read_bytes())}).status_code==503
    detector.load_model.cache_clear()

def test_oversized():
    assert client.post('/api/tampering/predict',files={'file':('big.pdf',b'x'*(10*1024*1024+1))}).status_code==413
