## Delivery checks

Passed in this session
- Upstream Member 2 suite: 173 passed. Original main suite: 15 passed and one route-introspection test failed on the installed FastAPI version. Direct HTTP checks of the served pages passed.
- Synthetic original and edited PDFs: native PDF text and academic field extraction, exact-byte SHA-256, reference verdict and trained AI inference.
- Headless Chromium: selected a synthetic PDF on Upload, submitted it, opened Result, read VERIFIED and the AI score panel, then opened Details and checked the synthetic student name.
- Solidity compiled and deployed to a local Ganache node. The backend confirmed registration transactions, read matching hashes, rejected duplicates, returned no match after a byte change, and separately registered signed PDF bytes.
- pyHanko and generated VeriTrust demo certificate: visible stamp and PDF signing pipeline completed. The signature validated against the pinned certificate. Unsigned input and a file with an appended byte failed validation.
- FastAPI account and signing integration with mongomock and controlled embeddings: normalized signup, duplicate email rejection, login, current user, logout invalidation, anonymous route protection, owner-scoped records and enrollment, another user's challenge rejected, missing enrollment rejected, successful approval, mismatched embedding rejected, challenge expiry and replay rejected. This test used real encryption, PDF signing and blockchain transactions. The substitutes are exclusive to the validation harness.
- Actual face-recognition library rejected an empty synthetic frame.
- Extracted ZIP startup, certificate setup, API health and archive exclusion checks.

Unverified locally
- MongoDB 7 binary startup was denied by the execution environment. Persistent storage, actual Mongo indexes and concurrent requests need a live MongoDB run.
- A physical webcam, real same-person and different-person face comparisons, and PaddleOCR on a real scan were not exercised. There is no liveness detection.
- The complete Debian/Python 3.11 installation sequence was not run on a clean OS. Testing used the session's Python 3.12 environment and installed dependencies. Run tests/live_demo.py against your local services as described in README.

## Member 4 dashboard
A Chromium test against a freshly extracted archive passed for public document analysis, extracted fields, forensic score display, account creation and login/logout, consented camera enrollment, signature image upload, confirmed registration, SHA-256 lookup, camera-approved signing/download, signed-PDF validation and private records. The test used FastAPI, Ganache, the bundled forensic model and pyHanko. MongoDB storage was simulated with mongomock. Camera frames came from Chromium's simulated camera, and a deterministic embedding replaced the face matcher. Physical-camera matching, live MongoDB persistence and scanned-document OCR still require local validation.

Member dataset update: 50 unique PDF hashes, 30 original and 20 tampered. Five-fold grouped out-of-fold predictions classified all 50 correctly on this single collection; final deployment model fitted on all 50.
Fresh ZIP upload test: all 50 documents passed SHA-256 equality, exact label, verdict and independent model prediction under a renamed filename. A byte-modified upload with an existing reference filename returned unknown reference.
