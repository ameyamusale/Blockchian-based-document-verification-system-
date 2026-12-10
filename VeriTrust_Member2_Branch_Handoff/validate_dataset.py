"""Validate all local dataset PDFs against a running integrated application."""
import argparse, csv, time
from pathlib import Path
import httpx

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--url',default='http://127.0.0.1:8000/api/upload')
    p.add_argument('--dataset',type=Path,default=Path(__file__).resolve().parent/'dataset')
    p.add_argument('--report',type=Path,default=Path('upload_validation.csv'))
    args=p.parse_args(); rows=[]
    with httpx.Client(timeout=120) as client:
        for folder, expected in [('original','original_like'),('tampered','tampered')]:
            for file in sorted((args.dataset/folder).glob('*.pdf')):
                start=time.perf_counter(); row=dict(file=file.name,expected=expected,prediction='',score='',ocr_method='',http_status='',passed=False,error='')
                try:
                    r=client.post(args.url,files={'file':(file.name,file.read_bytes(),'application/pdf')}); row['http_status']=r.status_code; r.raise_for_status(); body=r.json(); t=body.get('tampering',{}); row.update(prediction=t.get('prediction'),score=t.get('tampering_score'),ocr_method=body.get('extraction',{}).get('method')); row['passed']=row['prediction']==expected and bool(t.get('description')) and bool(row['ocr_method']) and bool(body.get('document'))
                except Exception as exc: row['error']=type(exc).__name__
                row['seconds']=round(time.perf_counter()-start,3); rows.append(row)
    if not rows: raise SystemExit('No dataset PDFs found')
    with args.report.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    passed=sum(r['passed'] for r in rows); print(f'{passed}/{len(rows)} passed; report: {args.report}')
    return 0 if passed==len(rows)==50 and sum(r['expected']=='original_like' for r in rows)==30 else 1
if __name__=='__main__': raise SystemExit(main())
