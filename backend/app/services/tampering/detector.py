"""Explain the fixed V3 logistic model in standardized log-odds units."""
from functools import lru_cache
from pathlib import Path
import joblib
import numpy as np
import sklearn
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from .features import FEATURE_NAMES, extract

MODEL_PATH = Path(__file__).resolve().parents[3] / 'ml/models/tampering.joblib'

class ModelUnavailable(RuntimeError):
    pass

@lru_cache(maxsize=1)
def load_model():
    try:
        artifact = joblib.load(MODEL_PATH)  # trusted bundled artifact only
        model = artifact['model']
        if (tuple(artifact['feature_names']) != FEATURE_NAMES or
            artifact['sklearn_version'] != sklearn.__version__ or
            not isinstance(model, Pipeline) or len(model.steps) != 2 or
            not isinstance(model.steps[0][1], StandardScaler) or
            not isinstance(model.steps[1][1], LogisticRegression) or
            list(model.classes_) != [0, 1] or model.n_features_in_ != len(FEATURE_NAMES)):
            raise ValueError('Incompatible model schema')
        return model
    except Exception as exc:
        raise ModelUnavailable('Trusted V3 model missing or incompatible') from exc

def predict(data: bytes):
    features, evidence = extract(data)
    model = load_model()
    x = np.array([[features[k] for k in FEATURE_NAMES]], dtype=float)
    scaler, classifier = (step[1] for step in model.steps)
    z = scaler.transform(x)[0]
    contributions = z * classifier.coef_[0]
    intercept = float(classifier.intercept_[0])
    log_odds = float(model.decision_function(x)[0])
    score = float(model.predict_proba(x)[0, 1])
    label = int(model.predict(x)[0])
    rows = [dict(feature=k, value=float(features[k]), standardized_value=float(z[i]), log_odds_contribution=float(contributions[i]), direction='toward_tampered' if contributions[i]>0 else 'toward_original' if contributions[i]<0 else 'neutral') for i,k in enumerate(FEATURE_NAMES)]
    rows.sort(key=lambda r: abs(r['log_odds_contribution']), reverse=True)
    indicators = []
    for key, phrase in [('white_fill_text_overlaps_per_page', 'white-filled regions intersecting extracted text'), ('redactions_per_page', 'redaction objects'), ('overlapping_spans_per_page', 'overlapping text spans')]:
        if features[key] > 0:
            indicators.append(phrase)
    if label:
        description = 'The model flags this PDF as potentially tampered.'
    else:
        description = 'The model classifies this PDF as original-like; authenticity is not established.'
    if indicators:
        description += ' Observed indicators: ' + '; '.join(indicators) + '. These may also occur in legitimate PDFs.'
    else:
        description += ' No white-fill/text intersections, redaction objects or overlapping text spans were detected.'
    description += ' The model score is uncalibrated.'
    return dict(description=description, status='prediction_completed', prediction='tampered' if label else 'original_like', tampering_score=score, score_calibrated=False, features=features, explanation=dict(method='standardized_logistic_log_odds', intercept=intercept, log_odds=log_odds, contributions=rows), evidence=evidence, limitations=['Model trained on a small single-workflow dataset; generalization is unverified.', 'Score is uncalibrated; original_like does not establish authenticity.', 'Evidence regions are heuristic, not proof or causal attribution. Coordinates are unrotated page points.'])
