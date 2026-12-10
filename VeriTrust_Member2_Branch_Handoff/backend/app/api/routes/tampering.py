"""Forensic feature endpoint; deliberately does not claim ML predictions."""
from fastapi import APIRouter, File, HTTPException, UploadFile
from starlette.concurrency import run_in_threadpool
from app.services.tampering.features import extract, UnsupportedPDF, MAX_BYTES

router = APIRouter(tags=['tampering'])

@router.post('/api/tampering/features')
async def forensic_features(file: UploadFile = File(...)):
    try:
        data = await file.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise HTTPException(413, 'PDF exceeds size limit')
        try:
            features, evidence = await run_in_threadpool(extract, data)
        except UnsupportedPDF as exc:
            raise HTTPException(422, str(exc)) from exc
        return {'status': 'features_extracted', 'features': features, 'evidence': evidence, 'prediction': None}
    finally:
        await file.close()

from app.services.tampering.detector import predict, ModelUnavailable

@router.post('/api/tampering/predict')
async def predict_tampering(file: UploadFile = File(...)):
    try:
        data = await file.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise HTTPException(413, 'PDF exceeds size limit')
        try:
            return await run_in_threadpool(predict, data)
        except UnsupportedPDF as exc:
            raise HTTPException(422, str(exc)) from exc
        except ModelUnavailable as exc:
            raise HTTPException(503, str(exc)) from exc
    finally:
        await file.close()
