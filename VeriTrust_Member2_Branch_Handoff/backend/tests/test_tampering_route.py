from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.api.routes.tampering import router
app = FastAPI()
app.include_router(router)
client = TestClient(app)
ROOT = Path(__file__).resolve().parents[2]

def test_original_and_tampered():
    for label in ('original', 'tampered'):
        p = next((ROOT/'dataset'/label).glob('*.pdf'))
        r = client.post('/api/tampering/features', files={'file': ('unknown.pdf', p.read_bytes(), 'application/pdf')})
        assert r.status_code == 200, r.text
        assert len(r.json()['features']) == 12
        assert r.json()['prediction'] is None
        if label == 'tampered': assert r.json()['evidence']

def test_invalid():
    assert client.post('/api/tampering/features', files={'file': ('bad.pdf', b'bad', 'application/pdf')}).status_code == 422

def test_oversized():
    assert client.post('/api/tampering/features', files={'file': ('big.pdf', b'x'*(10*1024*1024+1), 'application/pdf')}).status_code == 413
