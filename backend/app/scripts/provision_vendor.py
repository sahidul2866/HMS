"""Provision a separate vendor account/key store without touching hospital users."""
import json
import os
import secrets
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from app.vendor_console import DATA_DIR, pwd


def private_write(path, content):
    descriptor = os.open(path, os.O_WRONLY|os.O_CREAT|os.O_EXCL, 0o600)
    with os.fdopen(descriptor,'w') as target: target.write(content)


def provision_vendor(username='vendor_superadmin', password=None):
    DATA_DIR.mkdir(parents=True,exist_ok=True,mode=0o700)
    DATA_DIR.chmod(0o700)
    if (DATA_DIR/'config.json').exists():
        return {'username':json.loads((DATA_DIR/'config.json').read_text())['username'], 'created':False}
    password = password or secrets.token_urlsafe(18)
    if len(password)<12: raise ValueError('Vendor password must have at least 12 characters')
    key=rsa.generate_private_key(public_exponent=65537,key_size=3072)
    private_write(DATA_DIR/'signing-private.pem',key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()).decode())
    private_write(DATA_DIR/'signing-public.pem',key.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo).decode())
    private_write(DATA_DIR/'config.json',json.dumps({'username':username,'password_hash':pwd.hash(password),'session_secret':secrets.token_urlsafe(48)}))
    return {'username':username,'password':password,'created':True}


if __name__=='__main__':
    result=provision_vendor(os.environ.get('VENDOR_ADMIN_USERNAME','vendor_superadmin'),os.environ.get('VENDOR_ADMIN_PASSWORD'))
    print(json.dumps(result))
