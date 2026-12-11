"""Local demo account, registry and approval API."""
import hashlib
import hmac
import io
import os
import re
import secrets
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field
from cryptography.fernet import Fernet
from PIL import Image
from app.services.blockchain_service import lookup, register

router = APIRouter(prefix="/api")
bearer = HTTPBearer()
def now():
    return datetime.now(timezone.utc)

@lru_cache
def db():
    from pymongo import MongoClient
    database = MongoClient(os.environ["MONGO_URI"], serverSelectionTimeoutMS=3000).veritrust
    database.users.create_index("email", unique=True)
    for collection in (database.sessions, database.challenges):
        collection.create_index("expires", expireAfterSeconds=0)
    return database

def digest(data):
    return hashlib.sha256(data).hexdigest()

def cipher():
    return Fernet(os.environ["ASSET_KEY"].encode())

def password_hash(password, salt):
    return hashlib.scrypt(password.encode(), salt=salt, n=2**15, r=8, p=1, maxmem=64*1024**2)

class Credentials(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(min_length=10, max_length=128)

@router.post("/signup",status_code=201)
def signup(body: Credentials):
    from pymongo.errors import DuplicateKeyError
    email = body.email.strip().casefold()
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        raise HTTPException(422, "Invalid email")
    salt = secrets.token_bytes(16)
    try:
        db().users.insert_one({"email":email,"salt":salt,"password":password_hash(body.password,salt)})
    except DuplicateKeyError:
        raise HTTPException(409, "Email already registered")
    return {"email":email}

@router.post("/login")
def login(body: Credentials):
    user = db().users.find_one({"email":body.email.strip().casefold()})
    candidate = password_hash(body.password,user["salt"] if user else bytes(16))
    if not user or not hmac.compare_digest(candidate,user["password"]):
        raise HTTPException(401,"Invalid credentials")
    token = secrets.token_urlsafe(32)
    db().sessions.insert_one({"_id":digest(token.encode()),"owner":user["_id"],"expires":now()+timedelta(hours=4)})
    return {"access_token":token,"token_type":"bearer"}

def session(credentials: HTTPAuthorizationCredentials = Depends(bearer)):
    record = db().sessions.find_one({"_id":digest(credentials.credentials.encode()),"expires":{"$gt":now()}})
    if not record:
        raise HTTPException(401,"Login required")
    return record

@router.get("/me")
def me(s=Depends(session)):
    user = db().users.find_one({"_id":s["owner"]})
    return {
        "email":user["email"],
        "face_enrolled":"face" in user,
        "face_photo_saved":"face_photo" in user,
        "signature_saved":"ink" in user,
    }

@router.post("/logout")
def logout(s=Depends(session)):
    db().sessions.delete_one({"_id":s["_id"]})
    return {"logged_out":True}

def read(file, limit=10*1024**2):
    data=file.file.read(limit+1)
    if not data or len(data)>limit:
        raise HTTPException(413,"Empty or oversized upload")
    return data

def picture(data):
    try:
        im=Image.open(io.BytesIO(data))
        if im.format not in ("JPEG","PNG") or im.width*im.height>4000000:
            raise ValueError()
        return im.convert("RGB")
    except Exception:
        raise HTTPException(422,"Use a JPEG or PNG under 4 megapixels")

def embedding(data):
    import face_recognition
    import numpy as np
    vectors=face_recognition.face_encodings(np.array(picture(data)))
    if len(vectors)!=1:
        raise HTTPException(422,"Capture exactly one face")
    return vectors[0].astype("<f8")

def normalized_face_photo(data):
    image=picture(data)
    image.thumbnail((640,480))
    out=io.BytesIO()
    image.save(out,"JPEG",quality=85)
    return out.getvalue()

@router.post("/face")
def enroll(file:UploadFile, consent:bool=Form(...),s=Depends(session)):
    if not consent:
        raise HTTPException(422,"Consent required")
    data=read(file,3000000)
    template=cipher().encrypt(embedding(data).tobytes())
    photo=cipher().encrypt(normalized_face_photo(data))
    db().users.update_one(
        {"_id":s["owner"]},
        {"$set":{"face":template,"face_photo":photo},"$inc":{"revision":1}},
    )
    return {"enrolled":True}

@router.post("/signature")
def signature(file:UploadFile,s=Depends(session)):
    image=picture(read(file,3000000))
    image.thumbnail((800,300))
    out=io.BytesIO()
    image.save(out,"PNG")
    db().users.update_one({"_id":s["owner"]},{"$set":{"ink":cipher().encrypt(out.getvalue())},"$inc":{"revision":1}})
    return {"saved":True}

@router.post("/registry/lookup")
def public_lookup(file:UploadFile):
    value=digest(read(file))
    return {"hash":value,**lookup(value)}

@router.post("/registry/register")
def registration(file:UploadFile,s=Depends(session)):
    result=register(digest(read(file)))
    db().records.insert_one({"owner":s["owner"],"kind":"registration",**result})
    return result

@router.get("/records")
def records(s=Depends(session)):
    return list(db().records.find({"owner":s["owner"]},{"_id":0,"owner":0}).limit(100))

@router.post("/challenge")
def challenge(file:UploadFile,s=Depends(session)):
    user=db().users.find_one({"_id":s["owner"]})
    if not user.get("face") or not user.get("ink"):
        raise HTTPException(409,"Enroll a face and save a signature first")
    pdf=read(file)
    if not pdf.startswith(b"%PDF-"):
        raise HTTPException(422,"Select a PDF")
    nonce=secrets.token_urlsafe(32)
    db().challenges.insert_one({"_id":digest(nonce.encode()),"owner":s["owner"],"hash":digest(pdf),"revision":user["revision"],"expires":now()+timedelta(seconds=60)})
    return {"challenge":nonce,"expires_in":60}

@router.post("/sign")
def sign(file:UploadFile,capture:UploadFile,challenge:str=Form(...),s=Depends(session)):
    import numpy as np
    from app.services.pdf_signing import stamp_and_sign
    pdf=read(file)
    original=digest(pdf)
    approval=db().challenges.find_one_and_delete({"_id":digest(challenge.encode()),"owner":s["owner"],"hash":original,"expires":{"$gt":now()}})
    if not approval:
        raise HTTPException(403,"Invalid or expired challenge")
    user=db().users.find_one({"_id":s["owner"],"revision":approval["revision"]})
    if not user or not user.get("ink") or not user.get("face"):
        raise HTTPException(409,"Enrollment changed")
    distance=np.linalg.norm(embedding(read(capture,3000000))-np.frombuffer(cipher().decrypt(user["face"]),dtype="<f8"))
    if not distance <= 0.5:
        raise HTTPException(403,"Face mismatch")
    signed=stamp_and_sign(pdf,cipher().decrypt(user["ink"]))
    db().records.insert_one({"owner":s["owner"],"kind":"signing approval","approved":now(),"original_hash":original,"signed_hash":digest(signed)})
    return Response(signed,media_type="application/pdf",headers={"Content-Disposition":"attachment; filename=VeriTrust-signed.pdf","Cache-Control":"no-store"})

@router.post("/signature/verify")
def verify_pdf(file:UploadFile):
    from app.services.pdf_signing import verify
    return verify(read(file))
