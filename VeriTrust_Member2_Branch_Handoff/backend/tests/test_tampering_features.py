from pathlib import Path
import sys
import pytest
import pymupdf as fitz
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.services.tampering.features import extract, FEATURE_NAMES, UnsupportedPDF
ROOT=Path(__file__).resolve().parents[2]
@pytest.mark.parametrize('path', sorted((ROOT/'dataset').glob('*/*.pdf')))
def test_dataset(path):
    data=path.read_bytes(); f,e=extract(data)
    assert tuple(f)==FEATURE_NAMES
    assert all(v>=0 for v in f.values())
    assert (f,e)==extract(data)
    assert f['streams_per_page']>=1
    if path.parent.name=='tampered': assert any(x['type']=='white_fill' for x in e)
@pytest.mark.parametrize('data',[b'',b'not a pdf'])
def test_invalid(data):
    with pytest.raises(UnsupportedPDF): extract(data)
def test_no_text():
    with fitz.open() as d:
        d.new_page(); data=d.tobytes()
    with pytest.raises(UnsupportedPDF): extract(data)
def test_legitimate_white_fill():
    with fitz.open() as d:
        p=d.new_page(); p.draw_rect(fitz.Rect(20,20,100,50),fill=(1,1,1)); p.insert_text((25,40),'Example'); data=d.tobytes()
    f,e=extract(data); assert f['white_fills_per_page']==1; assert 'may be legitimate' in e[0]['description']
