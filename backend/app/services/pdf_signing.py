import io
import os
from pathlib import Path
import fitz
from fastapi import HTTPException
from pyhanko.sign import signers
from pyhanko.pdf_utils.incremental_writer import IncrementalPdfFileWriter
from pyhanko.pdf_utils.reader import PdfFileReader
from pyhanko.sign.validation import validate_pdf_signature
from pyhanko_certvalidator import ValidationContext
from asn1crypto import x509

def stamp_and_sign(pdf, image):
    try:
        with fitz.open(stream=pdf,filetype="pdf") as document:
            page=document[-1]
            rect=page.rect
            if rect.width<170 or rect.height<75 or document.get_sigflags()>0:
                raise ValueError()
            page.insert_image(fitz.Rect(12,rect.height-66,162,rect.height-22)*page.derotation_matrix,stream=image)
            page.insert_text(fitz.Point(12,rect.height-10)*page.derotation_matrix,"Approved via VeriTrust",fontsize=9)
            stamped=document.tobytes()
    except Exception:
        raise HTTPException(422,"Use an unsigned, readable PDF with room on the final page")
    signer=signers.SimpleSigner.load_pkcs12(os.environ["SIGNING_P12"],passphrase=os.environ["SIGNING_PASSWORD"].encode())
    writer=IncrementalPdfFileWriter(io.BytesIO(stamped))
    return signers.sign_pdf(writer,signers.PdfSignatureMetadata(field_name="VeriTrustApproval"),signer=signer).getvalue()

def verify(pdf):
    anchor=x509.Certificate.load(Path(os.environ["SIGNING_CERT_DER"]).read_bytes())
    try:
        sig=PdfFileReader(io.BytesIO(pdf)).embedded_signatures[-1]
        status=validate_pdf_signature(sig,signer_validation_context=ValidationContext(trust_roots=[anchor],allow_fetching=False))
        return {"valid":bool(status.bottom_line and sig.signer_cert.dump()==anchor.dump() and status.coverage.name=="ENTIRE_FILE"),"certificate":"VeriTrust demo"}
    except Exception:
        return {"valid":False,"certificate":"VeriTrust demo"}
