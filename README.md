Local registry: install Node 20, then run `cd blockchain && npm install && npm run chain`. In another terminal run `cd blockchain && npm run deploy`. Keep this chain running. Deployment writes backend/registry.json. The registrar is the local server wallet.

## Backend and frontend
Use Debian 12 (native or WSL2), Python 3.11, Node 20, and Docker. Run MongoDB with a persistent volume on loopback:
```sh
docker run -d --name veritrust-mongo -p 127.0.0.1:27017:27017 -v veritrust-mongo:/data/db mongo:7
```
From the project directory:
```sh
sudo apt-get update
sudo apt-get install -y build-essential cmake poppler-utils libopenblas-dev liblapack-dev python3.11-dev python3.11-venv
cd backend
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip wheel 'setuptools<81'
python -m pip install -r requirements-ocr.txt
python setup_demo.py
python -m uvicorn main:app --host 127.0.0.1 --port 8000 --env-file .env
```
Install Python development headers matching your interpreter. dlib builds from source when no wheel exists. Scanned documents use PaddleOCR and require model downloads on first use. For the embedded-text PDF demo, requirements.txt is sufficient. The frontend is served by FastAPI at http://localhost:8000. Camera access requires localhost or HTTPS. Use one browser tab for signing. Reloading the account page clears the in-memory access token.

## Demo
1. Upload dataset/original/demo.pdf on the Upload page. Review the extracted fields, verdict and separate AI panel. Try dataset/tampered/demo-edited.pdf.
2. Open Account & Signing. Sign up and log in. Consent to face enrollment, capture your own face, and upload a PNG/JPEG signature. The service encrypts the normalized face photo, face template, and normalized signature in MongoDB with ASSET_KEY. Camera frames are used in memory. Keep .env and private/ private.
3. Select the original PDF, register it and save its confirmed transaction reference. Check blockchain. Registering it again returns a duplicate error. Checking the edited file before registering it returns no match. The registrar address belongs to the server wallet. MongoDB records which account requested the action.
4. Click Sign with camera. The server consumes a 60-second challenge tied to the account, asset revision and original SHA-256. A match stamps the last page and signs with VeriTrust’s locally generated certificate. Self-enrollment and camera matching do not establish civil identity or liveness. An image replay can pass.
5. Select the downloaded PDF. Verify PDF signature checks the signature, complete-file coverage and local certificate. Register the signed PDF separately. My records shows only the current user’s registration and approval metadata.
6. Keep the local chain, Mongo volume, registry.json, private/ and .env between restarts. Run setup and deployment once. This is a loopback development service with unlocked development chain accounts.

## Repeatable checks
With the app, deployed contract and MongoDB running, install httpx in the backend environment and run `python ../tests/live_demo.py` from backend. To exercise signing as well, append paths to two different consenting people's single-face JPEGs. The script sends frames to the local demo only and creates test accounts. The browser demo takes fresh camera frames. Neither workflow tests liveness. See STATUS.md for the checks actually run before delivery.

## Member 4 dashboard
Open http://localhost:8000/ for the integrated workspace. Select a document and run verification to see the checklist verdict, extraction details, AI evidence, registry lookup and PDF signature check. Hash lookup also works without uploading a file. Under Identity, create an account or log in, consent to face enrollment and save your signature. Signing uses a fresh camera capture and downloads a signed PDF. Select that download to register or verify it. Records shows your private signing approvals and registration transactions. Legacy upload/result/details pages remain available.

## Member dataset model update
The deployed model was fitted on the 30 original and 20 tampered PDFs in the member dataset. The lookup file backend/ml/reference_hashes.json maps exact SHA-256 hashes to known labels. A changed file is unknown to that index unless its digest also has a reference. The original user PDFs are excluded from this distribution. The two synthetic PDFs remain smoke-test examples. Model output is a separate forensic estimate. See backend/ml/reports/evaluation.json for grouped validation.
