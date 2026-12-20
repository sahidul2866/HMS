"""Create private Droplet settings with fresh secrets and the vendor-issued seed license."""
import argparse
import getpass
import json
import os
from pathlib import Path
import secrets


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--domain', required=True, help='Hostname only, e.g. hms.example.com')
    parser.add_argument('--email', required=True, help='Administrator and TLS contact email')
    parser.add_argument('--public-key', type=Path, required=True)
    parser.add_argument('--license', type=Path, required=True)
    args = parser.parse_args()
    if any(c in args.domain for c in '/: \n') or '.' not in args.domain:
        parser.error('Use a domain hostname without https:// or a path')
    if '@' not in args.email or any(c in args.email for c in '\r\n'):
        parser.error('A valid contact email is required')
    destination = Path(__file__).resolve().with_name('.env')
    if destination.exists():
        parser.error('.env already exists; edit it to preserve database credentials')
    public = args.public_key.read_text().strip()
    token = args.license.read_text().strip()
    if 'PUBLIC KEY' not in public or 'PRIVATE KEY' in public or len(token.split('.')) != 3:
        parser.error('Supply the vendor PUBLIC key and signed license file')
    password = getpass.getpass('Initial SAVEON administrator password (12+ characters): ')
    if len(password) < 12 or password != getpass.getpass('Confirm administrator password: '):
        parser.error('Passwords must match and contain at least 12 characters')
    database_password = secrets.token_urlsafe(32)
    values = dict(SAVEON_DOMAIN=args.domain, ACME_EMAIL=args.email,
                  POSTGRES_PASSWORD=database_password,
                  DATABASE_URL=f'postgresql+psycopg://saveon:{database_password}@db:5432/saveon',
                  SECRET_KEY=secrets.token_urlsafe(48),
                  HOSPITAL_ID='2bede456-25ab-5c0a-bdac-e1b7c78adb1a',
                  LICENSE_PUBLIC_KEY=public, HMS_LICENSE_TOKEN=token,
                  HMS_ADMIN_USERNAME='saveon_admin', HMS_ADMIN_EMAIL=args.email,
                  HMS_ADMIN_PASSWORD=password, FRONTEND_ORIGINS='https://'+args.domain)
    descriptor = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, 'w') as target:
        target.write('\n'.join(key+'='+json.dumps(value) for key,value in values.items())+'\n')
    print('Created owner-only .env. License validation occurs during API bootstrap. Keep private signing keys off the Droplet.')


if __name__ == '__main__':
    main()
