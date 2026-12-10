"""Reproducible grouped evaluation; only trusted local artifacts should be loaded."""
import csv, hashlib, json, re, sys
from pathlib import Path
import joblib
import numpy as np
import pymupdf
import sklearn
from sklearn.base import clone
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.svm import SVC
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.metrics import accuracy_score, balanced_accuracy_score, precision_score, recall_score, f1_score, confusion_matrix
from app.services.tampering.features import FEATURE_NAMES, extract
ROOT=Path(__file__).resolve().parents[2]
SEED=42

def load_data(root=ROOT):
    X=[]; y=[]; groups=[]; seen=set()
    for label in ('original','tampered'):
        for p in sorted((root/'dataset'/label).glob('*.pdf')):
            data=p.read_bytes(); digest=hashlib.sha256(data).hexdigest()
            if digest in seen: raise ValueError('Duplicate PDF')
            seen.add(digest)
            with pymupdf.open(stream=data,filetype='pdf') as doc:
                text='\n'.join(page.get_text() for page in doc)
            ids=set(re.findall(r'\bABC ID\s*:\s*(\d+)',text,re.I))
            if len(ids)!=1: raise ValueError('Missing or ambiguous ABC ID; manual grouping required: '+p.name)
            groups.append(next(iter(ids)))
            f,_=extract(data); X.append([f[k] for k in FEATURE_NAMES]); y.append(int(label=='tampered'))
    return np.array(X),np.array(y),np.array(groups)

def models():
    return {'random_forest':RandomForestClassifier(n_estimators=200,random_state=SEED,class_weight='balanced'), 'svm':make_pipeline(StandardScaler(),SVC(kernel='rbf',class_weight='balanced')), 'logistic_regression':make_pipeline(StandardScaler(),LogisticRegression(max_iter=2000,class_weight='balanced',random_state=SEED))}

def metrics(y,p):
    return dict(accuracy=accuracy_score(y,p),balanced_accuracy=balanced_accuracy_score(y,p),precision=precision_score(y,p,zero_division=0),recall=recall_score(y,p,zero_division=0),f1=f1_score(y,p,zero_division=0),confusion_matrix=confusion_matrix(y,p,labels=[0,1]).tolist())

def run(root=ROOT):
    X,y,g=load_data(root)
    tr,te=next(StratifiedGroupKFold(5,shuffle=True,random_state=SEED).split(X,y,g))
    assert not set(g[tr]) & set(g[te])
    folds=list(StratifiedGroupKFold(4,shuffle=True,random_state=SEED).split(X[tr],y[tr],g[tr]))
    for a,b in folds:
        assert not set(g[tr][a]) & set(g[tr][b]); assert len(set(y[tr][a]))==len(set(y[tr][b]))==2
    assert len(set(y[te]))==2
    def compare(cols):
        results={}
        for name,model in models().items():
            scores=[]
            for a,b in folds:
                m=clone(model).fit(X[tr[a]][:,cols],y[tr[a]])
                scores.append(metrics(y[tr[b]],m.predict(X[tr[b]][:,cols]))['f1'])
            results[name]={'cv_f1':scores,'mean_cv_f1':float(np.mean(scores))}
        return results
    cols=list(range(len(FEATURE_NAMES))); results=compare(cols)
    winner=max(results,key=lambda n:(results[n]['mean_cv_f1'],n=='logistic_regression',n=='svm'))
    fitted=models()[winner].fit(X[tr],y[tr]); test=metrics(y[te],fitted.predict(X[te]))
    excluded={'objects_per_page','streams_per_page','white_fills_per_page','redactions_per_page','white_fill_text_overlaps_per_page','drawings_per_page'}
    reduced=[i for i,k in enumerate(FEATURE_NAMES) if k not in excluded]
    ablation=compare(reduced)
    report=dict(seed=SEED,documents=len(y),groups=len(set(g)),train_size=len(tr),test_size=len(te),train_labels=np.bincount(y[tr],minlength=2).tolist(),test_labels=np.bincount(y[te],minlength=2).tolist(),candidates=results,selected=winner,held_out=test,ablation_excluded=sorted(excluded),ablation_cv=ablation,feature_names=list(FEATURE_NAMES),sklearn_version=sklearn.__version__,limitations='Single template/editing workflow; ABC ID grouping does not establish independent editing methods. Ablation is exploratory; remaining features may still encode editing artifacts. Scores are not calibrated probabilities.')
    out=root/'backend/ml'; (out/'models').mkdir(exist_ok=True); (out/'reports').mkdir(exist_ok=True)
    joblib.dump({'model':fitted,'feature_names':FEATURE_NAMES,'sklearn_version':sklearn.__version__,'labels':{0:'original',1:'tampered'}},out/'models/tampering.joblib')
    (out/'reports/evaluation.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2)); return report
if __name__=='__main__': run()
