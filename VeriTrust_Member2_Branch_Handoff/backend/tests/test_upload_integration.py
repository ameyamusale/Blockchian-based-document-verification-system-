from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.services.tampering import integration
from app.services.tampering.detector import ModelUnavailable
from app.services.tampering.features import UnsupportedPDF
import pytest

@pytest.mark.parametrize('suffix', ['txt','png','csv'])
def test_non_pdf(suffix):
    result = integration.analyze_upload('sample.'+suffix,b'')
    assert result['status']=='unsupported' and result['prediction'] is None and result['description']

@pytest.mark.parametrize('error,status', [(ModelUnavailable('x'),'unavailable'),(UnsupportedPDF('x'),'unsupported'),(RuntimeError('x'),'unavailable')])
def test_optional_failure(monkeypatch,error,status):
    def fail(data): raise error
    monkeypatch.setattr(integration,'predict',fail)
    result=integration.analyze_upload('sample.pdf',b'')
    assert result['status']==status and result['prediction'] is None

@pytest.mark.parametrize('label,expected',[('original','original_like'),('tampered','tampered')])
def test_real_pdf(label,expected):
    root=Path(__file__).resolve().parents[2]
    file=next((root/'dataset'/label).glob('*.pdf'))
    assert integration.analyze_upload(file.name,file.read_bytes())['prediction']==expected
