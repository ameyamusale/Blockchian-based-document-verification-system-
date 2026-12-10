import csv
from pathlib import Path
import hashlib
from app.services.tampering.features import extract, FEATURE_NAMES
ROOT=Path(__file__).resolve().parents[2]
def main():
    rows=[]; seen=set()
    for label in ('original','tampered'):
        for p in sorted((ROOT/'dataset'/label).glob('*.pdf')):
            data=p.read_bytes(); digest=hashlib.sha256(data).hexdigest()
            if digest in seen: raise ValueError('Duplicate PDF: '+p.name)
            seen.add(digest)
            f,_=extract(data); rows.append(dict(file=p.name,label=label,sha256=digest,**f))
    if not rows: raise ValueError('No dataset PDFs')
    with (ROOT/'features.csv').open('w',newline='') as out:
        w=csv.DictWriter(out,fieldnames=['file','label','sha256',*FEATURE_NAMES]); w.writeheader(); w.writerows(rows)
    print(f'Extracted {len(FEATURE_NAMES)} features from {len(rows)} PDFs')
if __name__=='__main__': main()
