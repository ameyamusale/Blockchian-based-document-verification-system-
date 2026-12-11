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
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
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

def run(dataset_root):
    from sklearn.model_selection import cross_val_predict
    X, y, groups = load_data(dataset_root)
    model = make_pipeline(StandardScaler(), LogisticRegression(
        max_iter=2000, class_weight="balanced", random_state=SEED))
    folds = list(StratifiedGroupKFold(5, shuffle=True, random_state=SEED).split(X,y,groups))
    for train, test in folds:
        assert set(groups[train]).isdisjoint(groups[test])
    predicted = cross_val_predict(model, X, y, cv=folds)
    model.fit(X, y)
    manifest = {}
    for label in ("original","tampered"):
        for p in sorted((dataset_root/"dataset"/label).glob("*.pdf")):
            manifest[hashlib.sha256(p.read_bytes()).hexdigest()] = label
    out = ROOT/"backend/ml"
    (out/"reports").mkdir(exist_ok=True)
    report = {"documents":len(y), "groups":len(set(groups)), "seed":SEED,
        "labels":["original","tampered"], "grouped_5fold_confusion_matrix":confusion_matrix(y,predicted).tolist(),
        "fold_sizes":[len(test) for _,test in folds], "final_training_count":len(y),
        "limitations":"One document collection and editing workflow. These folds are not an external benchmark."}
    joblib.dump({"model":model,"feature_names":FEATURE_NAMES,"sklearn_version":sklearn.__version__,
        "labels":{0:"original",1:"tampered"}},out/"models/tampering.joblib")
    (out/"reference_hashes.json").write_text(json.dumps(manifest,sort_keys=True,indent=2))
    (out/"reports/evaluation.json").write_text(json.dumps(report,indent=2))
    print(json.dumps(report))

if __name__ == "__main__":
    run(Path(sys.argv[1]))
