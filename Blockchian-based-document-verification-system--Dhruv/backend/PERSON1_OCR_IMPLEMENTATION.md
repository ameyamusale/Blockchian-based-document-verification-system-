# Person 1 — OCR and document extraction implementation

This phase is limited to Person 1's OCR/extraction contribution. It does not
change the frontend, smart contract, blockchain registration, or ledger flow.

## Improvements included

- Scanned PDFs are rendered at 300 DPI by default (configurable from 72–600 DPI).
- Added grayscale conversion, autocontrast, small-scan upscaling, median denoising,
  contrast enhancement, and sharpening before OCR.
- PaddleOCR is run against both the original and enhanced image; the result with
  the stronger recognition confidence is selected.
- Normalized PaddleOCR result handling for structured v3 results and legacy v2
  recognition rows.
- Fixed text joining so OCR tokens and PDF pages are separated by real newline
  characters. This allows the field parser to recognize labels on separate lines.
- Subject extraction now handles both one-token-per-word OCR output and complete
  subject rows returned as one OCR item.
- Removed hardcoded guesses for a missing student name/university. Missing values
  remain missing internally rather than being filled with an unrelated identity.

## Run

From the `backend` directory:

```bash
python -m pytest -q
uvicorn main:app --reload
```

For scanned PDFs/images, install PaddleOCR and its CPU runtime in the active
Python environment. PDF rendering also requires Poppler to be installed and
available on PATH; otherwise set `POPPLER_PATH` to its `bin` directory.

## Validation note

The automated suite validates preprocessing, OCR result normalization, confidence
selection, parser behavior, and API compatibility. PaddleOCR is not installed in
the build environment, so live neural OCR accuracy could not be benchmarked here.
The bundled 50-card dataset consists of PDFs with embedded text; these are useful
for extraction regression tests but do not constitute a scanned-image OCR test set.
