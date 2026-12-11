"""Run against your local demo. Creates two synthetic accounts and a registry entry."""
import hashlib
import io
import os
import secrets
import sys
from pathlib import Path
import fitz
import httpx
from PIL import Image, ImageDraw

root=Path(__file__).resolve().parents[1]
api=httpx.Client(base_url="http://localhost:8000/api/",timeout=120,trust_env=False)
def request(method,path,expected=200,**kwargs):
    r=api.request(method,path,**kwargs)
    assert r.status_code==expected,(method,path,r.status_code)
    return r
def account():
    email=f"demo-{secrets.token_hex(8)}@example.invalid"
    pwd=secrets.token_urlsafe(20)
    request("POST","signup",201,json={"email":" "+email.upper()+" ","password":pwd})
    request("POST","signup",409,json={"email":email,"password":pwd})
    token=request("POST","login",json={"email":email,"password":pwd}).json()["access_token"]
    headers={"Authorization":"Bearer "+token}
    assert request("GET","me",headers=headers).json()["email"]==email
    return headers

def main():
    alice,bob=account(),account()
    doc=fitz.open(root/"dataset/original/demo.pdf")
    doc[-1].insert_text((72,280),"Synthetic run "+secrets.token_hex(12))
    pdf=doc.tobytes()
    upload={"file":("test.pdf",pdf)}
    expected=hashlib.sha256(pdf).hexdigest()
    result=request("POST","upload",files=upload).json()
    assert result["document"]["name"]=="Demo Example" and result["tampering"]["status"]=="prediction_completed"
    registered=request("POST","registry/register",headers=alice,files=upload).json()
    assert registered["transaction"] and registered["hash"]==expected
    assert request("POST","registry/lookup",files=upload).json()["verified"]
    request("POST","registry/register",409,headers=alice,files=upload)
    changed=request("POST","registry/lookup",files={"file":("changed.pdf",pdf+b"\n")}).json()
    assert changed["available"] and not changed["verified"]
    assert request("GET","records",headers=bob).json()==[]
    request("POST","challenge",409,headers=bob,files=upload)
    print("PASS accounts, normalized duplicate email, OCR/AI, chain, changed bytes and records isolation")
    if len(sys.argv)==3:
        same,other=(Path(p).read_bytes() for p in sys.argv[1:])
        request("POST","face",headers=alice,files={"file":("face.jpg",same)},data={"consent":"true"})
        assert request("GET","me",headers=alice).json()["face_photo_saved"]
        image=Image.new("RGB",(160,60),"white")
        ImageDraw.Draw(image).text((10,20),"Synthetic approval",fill="black")
        ink=io.BytesIO()
        image.save(ink,"PNG")
        request("POST","signature",headers=alice,files={"file":("ink.png",ink.getvalue())})
        assert not request("GET","me",headers=bob).json()["face_enrolled"]
        def new():
            return request("POST","challenge",headers=alice,files=upload).json()["challenge"]
        def sign(key,face,owner,status):
            return request("POST","sign",status,headers=owner,data={"challenge":key},files={**upload,"capture":("frame.jpg",face)})
        key=new()
        sign(key,same,bob,403)
        sign(key,other,alice,403)
        sign(key,same,alice,403)
        key=new()
        signed=sign(key,same,alice,200).content
        sign(key,same,alice,403)
        file={"file":("signed.pdf",signed)}
        assert request("POST","signature/verify",files=file).json()["valid"]
        assert not request("POST","signature/verify",files=upload).json()["valid"]
        assert request("POST","registry/register",headers=alice,files=file).json()["hash"]!=expected
        print("PASS signing, wrong face, ownership, replay, signature validation and signed registration")
    else:
        print("SKIP face tests: supply two consented, different people's test images as arguments")
    request("POST","logout",headers=alice)
    request("GET","me",401,headers=alice)
    print("PASS logout")

if __name__=="__main__":
    main()
