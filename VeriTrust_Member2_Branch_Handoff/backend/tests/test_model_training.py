import sys
from pathlib import Path
import json
import joblib
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ml.train_model import load_data, ROOT, FEATURE_NAMES, SEED
from sklearn.model_selection import StratifiedGroupKFold

def test_group_split():
    X,y,g=load_data(); a,b=next(StratifiedGroupKFold(5,shuffle=True,random_state=SEED).split(X,y,g))
    assert X.shape==(50,12) and np.isfinite(X).all()
    assert not set(g[a]) & set(g[b])
    assert len(a)==40 and len(b)==10

def test_saved_model():
    X,y,g=load_data(); a,b=next(StratifiedGroupKFold(5,shuffle=True,random_state=SEED).split(X,y,g))
    artifact=joblib.load(ROOT/'backend/ml/models/tampering.joblib')
    assert tuple(artifact['feature_names'])==FEATURE_NAMES
    report=json.loads((ROOT/'backend/ml/reports/evaluation.json').read_text())
    assert np.mean(artifact['model'].predict(X[b])==y[b])==report['held_out']['accuracy']
