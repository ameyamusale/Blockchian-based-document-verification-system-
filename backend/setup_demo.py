"""Run once from backend before starting the local demo."""
from pathlib import Path
import secrets
from datetime import datetime,timedelta,timezone
from cryptography import x509
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import pkcs12
from cryptography.x509.oid import NameOID
import os
os.umask(0o077)
if Path(".env").exists() or Path("private").exists():
    raise SystemExit("Existing config or certificate found. Setup stopped.")
Path("private").mkdir()
pw=secrets.token_urlsafe(36)
key=rsa.generate_private_key(public_exponent=65537,key_size=3072)
name=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,"VeriTrust Demo Signing Certificate")])
now=datetime.now(timezone.utc)
cert=(x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
      .serial_number(x509.random_serial_number()).not_valid_before(now-timedelta(minutes=5)).not_valid_after(now+timedelta(days=365))
      .add_extension(x509.KeyUsage(True,True,False,False,False,False,False,None,None),critical=True).sign(key,hashes.SHA256()))
Path("private/veritrust.p12").write_bytes(pkcs12.serialize_key_and_certificates(b"VeriTrust",key,cert,None,serialization.BestAvailableEncryption(pw.encode())))
Path("private/veritrust.der").write_bytes(cert.public_bytes(serialization.Encoding.DER))
Path(".env").write_text(Path(".env.example").read_text()+"\nSIGNING_PASSWORD="+pw+"\nASSET_KEY="+Fernet.generate_key().decode()+"\n")
