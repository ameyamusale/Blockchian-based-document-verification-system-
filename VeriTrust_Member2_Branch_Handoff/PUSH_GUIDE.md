# Member 2 branch handoff — V7

This is a contribution overlay, not a replacement repository. Integration and browser acceptance testing are deferred at the user's request. No remote operations have been performed.

Use a clean local checkout of OCR commit `7a996ac5ce4e47a3569b8f2b4135d4869c3b1feb` on your own branch. If your branch already contains work or has diverged, stop and reconcile it first; do not reset or force-push.

From the extracted package, run (replace the path):

```sh
python integrate_ocr.py /path/to/repo/Blockchian-based-document-verification-system--Dhruv
```

Merge the package requirements into the existing backend dependency manifest; do not overwrite it. The installer copies the model, services, routes, tests, ML scripts and frontend panel and patches three existing files. Keep the supplied dataset locally at the nested project root for dataset-dependent tests; do not stage it or the CSV reports containing identifiers. Keep this package outside the Git checkout.

From the repository root, inspect `git status --short` and `git diff`. Stage only the intended changes (paths below are relative to the nested project):

- backend/app/main.py
- backend/app/api/routes/documents.py
- backend/app/api/routes/tampering.py
- backend/app/services/tampering/
- backend/ml/ (review contents first)
- backend/tests/test_tampering*.py, test_model_training.py, test_upload_integration.py, test_v6_dataset.py
- frontend/result.html, frontend/tampering.js
- the merged dependency manifest

Review `git diff --cached --stat` and `git diff --cached` before committing. Verify the current branch with `git branch --show-current`. Commit with `git commit -m "Add AI document tampering detection and explainable results"`, then `git push -u origin HEAD` only if the current branch is your intended personal branch. Do not force-push. This handoff is not certified as fully integrated: combined OCR tests, live upload tests and browser checks remain pending. See README V7 section for validation instructions. Do not publish student records, uploads, credentials or caches.
