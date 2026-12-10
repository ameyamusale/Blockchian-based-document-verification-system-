# VeriTrust Member 2 — V2
Cumulative contribution overlay for Dhruv branch (tree 2763777b67c152e0aba252d392644b4816ac7720), not a complete repository checkout. No remote changes. Copy backend/app/services/tampering, backend/ml and backend/tests/test_tampering_features.py into the target checkout; merge requirements manually. Keep dataset at repository root for local training. Do not publish academic records or CSV identifiers/hashes.

Run from extracted root:
```
python -m pip install -r requirements.txt
python prepare_dataset.py
python -m pytest -q backend/tests/test_tampering_features.py
```
Verified: 50 PDFs, 12 features, 54 passing tests. audit.csv retained from V1; features.csv regenerated. Use only FEATURE_NAMES as model inputs; file, label and sha256 are bookkeeping (label is target). Duplicate hashes checked, related document families not established. No training or API integration yet.

Features measure PDF objects, streams, white fills, redaction objects, font diversity, font-size variation, rare styles, text overlaps, white-fill/text intersections, images and drawings. Evidence is heuristic, not proof; bounding boxes are unrotated PyMuPDF page coordinates in points. Redaction objects may be unused. No OCR or raster forensic analysis; scanned/blank pages, repaired/encrypted PDFs and oversized inputs are rejected. Limits are preliminary, not a sandbox for hostile PDFs. All supplied tampered documents share an editing workflow; generalisation is unverified. Do not interpret test pass count as model accuracy.

## V2.1 – OCR branch compatibility overlay
Base: ocr/veda commit 7a996ac5ce4e47a3569b8f2b4135d4869c3b1feb.
The active modular project is inside `Blockchian-based-document-verification-system--Dhruv/` in that checkout, not the older top-level backend. Copy the supplied backend/app/services/tampering, backend/app/api/routes/tampering.py, backend/ml and backend/tests/test_tampering*.py into the corresponding nested project paths. Keep the existing OCR files unchanged. Merge dependencies from this requirements.txt into your environment; do not replace existing requirements. Use the supplied dataset at the nested project root if needed; do not commit personal academic records without permission.

In the nested project's backend/app/main.py add:
```python
from app.api.routes import tampering
app.include_router(tampering.router)
```
Add the include after app creation alongside the other routers. This is a separate diagnostic endpoint, POST /api/tampering/features, multipart field file. It returns 12 features, evidence and prediction=null. Invalid/unsupported PDFs return 422, oversized uploads 413. It does not change /api/upload or OCR verification status.

Run `python -m pytest -q backend/tests/test_tampering_features.py backend/tests/test_tampering_route.py` from this overlay root. 57 tests passed locally with an isolated FastAPI app; full OCR application integration has not been executed. This is a cumulative overlay, not a full checkout. No remote writes. V3 will add model training.

## V3 — Model training

Base remains OCR commit `7a996ac5ce4e47a3569b8f2b4135d4869c3b1feb`; this is a contribution overlay, not a full checkout. Run `python -m pip install -r requirements.txt`, `python train_model.py`, then `python -m pytest -q backend/tests`. scikit-learn 1.8 requires Python 3.11 or newer. Training regenerates features directly from PDFs; labels come from dataset directories. ABC ID is used only for grouping (two documents have missing/ambiguous PRN), never as an input or report field. Exact duplicate hashes are rejected. Fixed seed 42, 40 training / 10 held-out documents; four grouped folds on training only. Select by mean F1, ties favor logistic regression then SVM. Saved model is fitted on training only. Evaluation JSON contains fold scores and selected model's held-out confusion matrix (rows actual, columns predicted, original then tampered). Removing six structural features substantially reduces CV F1; perfect held-out results do not establish generalization to new editing workflows. Only load trusted local joblib artifacts; no calibrated probabilities or production authenticity verdicts. Existing feature endpoint unchanged; prediction integration is deferred to V4/V5.

## V4 — Explainable inference

Same pinned OCR base; no remote changes. Copy the updated tampering service and route, model artifact and tests as in V2.1. No OCR code is replaced. POST `/api/tampering/predict` accepts multipart `file` (PDF). Example: `curl -F 'file=@sample.pdf' http://localhost:8000/api/tampering/predict`. The existing feature endpoint is unchanged. The model is loaded lazily from the trusted bundled backend/ml/models/tampering.joblib and cached; restart after replacing it. The loader requires the exact V3 feature schema, sklearn version and StandardScaler + LogisticRegression pipeline. Do not load untrusted joblib files. Missing/incompatible model returns 503; unsupported PDF 422; oversized upload 413.

Prediction is `tampered` or `original_like`, not a verification verdict. `tampering_score` is the uncalibrated logistic output. Each contribution is coefficient times standardized feature value; intercept plus all contributions equals the decision log-odds. Positive contributions favor tampered, negative favor original_like, relative to the scaler's training mean. Evidence boxes are heuristic unrotated PDF page coordinates in points, not causal explanations or proof. Scanned PDFs remain unsupported. Full OCR app integration and upload-route verdict policy remain V5 tasks. Run `python -m pytest -q backend/tests` from overlay root; 114 tests passed, including 50 explanation consistency checks and five prediction API/error tests. These are not independent accuracy measurements. The V3 trained artifact is unchanged.

## V5 — Upload integration overlay

Pinned base: `7a996ac5ce4e47a3569b8f2b4135d4869c3b1feb` on `ocr/veda`. From a fresh local checkout of that commit, run `python integrate_ocr.py /path/to/checkout/Blockchian-based-document-verification-system--Dhruv` from this package. The installer checks expected source anchors and conflicting contribution files before writing; it does not verify the Git SHA itself. Verify the SHA locally first. It registers both diagnostic routes and adds an optional `tampering` field to the existing upload response, without modifying the verification verdict. It does not copy the dataset or replace OCR dependencies. Install overlay requirements alongside existing OCR dependencies; retain the dataset locally for tests and training, not public commits. The upload uses original bytes and executes inference in a worker thread. Unsupported formats and model failures return explicit status and null prediction without blocking OCR. Unexpected inference errors are logged. Existing OCR errors remain unchanged. Run `python -m pytest -q backend/tests` from this overlay root: 122 passed locally. Full checkout integration and OCR regression tests remain unverified because the checkout could not be downloaded into the execution environment. The installer targets the exact source anchors inspected through GitHub; test it on a fresh local checkout before pushing. No GitHub writes.

## V6 — Descriptions and acceptance validation
Prediction and optional upload responses now include a human-readable `description`, derived from the classification and observed indicators. It does not establish authenticity. Run `python -m pytest -q backend/tests` (173 passed in the overlay, including all 50 dataset predictions). This includes training samples and is not independent accuracy evidence.

For full acceptance, apply the overlay to a fresh pinned OCR checkout using `integrate_ocr.py`, retain the local dataset at the nested project root for tests, install both projects' dependencies and start `uvicorn main:app --host 127.0.0.1 --port 8000` from its backend. From this overlay root run `python validate_dataset.py`. It uploads every dataset PDF to the actual `/api/upload` endpoint and writes `upload_validation.csv` with expected/predicted classes, score, OCR method, HTTP status, elapsed time and pass/fail. Exit code zero requires 50 successful classifications with descriptions and OCR response fields, including 30 original files. This checks OCR response presence, not field-level OCR accuracy. Full OCR checkout execution remains unverified here. Do not publish dataset, CSV reports or academic identifiers without authorization. Use a fresh checkout rather than applying over V5 (installer refuses conflicting files). No remote changes.

## V7 candidate: frontend and pre-push validation

The integration script also adds `frontend/tampering.js` and registers it on the existing result page. It displays classification, score, description, evidence, contributions and limitations using text-only DOM insertion. No existing verification verdict is changed. The pinned OCR checkout is still required: direct GitHub clone was unavailable in the build environment. Apply the overlay to the nested project, run both suites, start the backend, then run `validate_dataset.py`. Open `/upload` and manually verify original, tampered and unsupported cases in the browser. Do not push until these checks pass. Existing frontend storage of full results in URLs and local storage is an upstream privacy concern; review before deployment. Do not commit uploads, student data, caches or credentials without authorization.
