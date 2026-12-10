# VeriTrust AI — Backend

## Run the API

From this `backend` directory:

```bash
uvicorn main:app --reload
```

API documentation: `http://127.0.0.1:8000/docs`

`main.py` is intentionally retained as a compatibility entry point. The FastAPI
application is assembled in `app/main.py`.

## Project layout

- `app/core/` — application paths and configuration
- `app/api/routes/` — HTTP endpoints (pages, document upload/lookup, health)
- `app/services/` — OCR, preprocessing, extraction, hashing, reference matching,
  verification, QR and blockchain operations
- `app/services/verification/` — typed verification schemas and rule engine
- `tests/` — automated pytest tests
- `scripts/` — manual development/demo scripts (not collected by pytest)
- `uploads/` — files received by the local API at runtime

## Run automated tests

From this `backend` directory:

```bash
python -m pytest -q tests
```

The scripts in `scripts/` are manual demos and may require optional local
dependencies, sample files, Poppler, or a running OCR environment.
