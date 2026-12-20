"""Offline vendor tooling. Never deploy the private signing key to a hospital."""
import argparse
import json
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID, uuid4

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from jose import jwt

from app.modules.licensing.service import LicenseClaims


def timestamp(value):
    parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if parsed.tzinfo is None:
        raise argparse.ArgumentTypeError('Use an explicit timezone, e.g. 2027-12-31T23:59:59+06:00')
    return int(parsed.timestamp())


def one_year_expiry(start):
    """Calendar anniversary; February 29 renews on February 28."""
    try:
        return start.replace(year=start.year + 1)
    except ValueError:
        return start.replace(year=start.year + 1, day=28)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    keys = sub.add_parser('keygen')
    keys.add_argument('--private-key', type=Path, required=True)
    keys.add_argument('--public-key', type=Path, required=True)
    issue = sub.add_parser('issue')
    issue.add_argument('--private-key', type=Path, required=True)
    issue.add_argument('--profile', type=Path, help='Hospital package with a fixed one-year subscription term')
    issue.add_argument('--hospital-id', type=UUID)
    issue.add_argument('--hospital-name')
    issue.add_argument('--modules', nargs='+', help='Purchased module codes, e.g. M10 M08')
    issue.add_argument('--starts-at', type=timestamp)
    issue.add_argument('--expires-at', type=timestamp)
    issue.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.command == 'keygen':
        if args.private_key.exists() or args.public_key.exists():
            parser.error('Key files already exist; choose new paths')
        key = rsa.generate_private_key(public_exponent=65537, key_size=3072)
        # Exclusive writes and private permissions from creation time.
        import os
        fd = os.open(args.private_key, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, 'wb') as target:
            target.write(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
        with args.public_key.open('xb') as target:
            target.write(key.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))
        print('Vendor key pair created. Keep the private key offline.')
        return
    if args.profile:
        if any([args.hospital_id, args.hospital_name, args.modules, args.expires_at]):
            parser.error('--profile cannot be combined with hospital/module/expiry overrides')
        profile = json.loads(args.profile.read_text())
        if profile.get('subscription', {}).get('term_years') != 1:
            parser.error('Profile must specify subscription.term_years = 1')
        args.hospital_id = UUID(profile['hospital_id'])
        args.hospital_name = profile['branding']['name']
        args.modules = profile['purchased_modules']
        start = datetime.fromtimestamp(args.starts_at, UTC) if args.starts_at else datetime.now(UTC)
        args.expires_at = int(one_year_expiry(start).timestamp())
    if not all([args.hospital_id, args.hospital_name, args.modules, args.expires_at]):
        parser.error('Provide --profile or hospital ID, name, modules and expiry')
    now = int(datetime.now(UTC).timestamp())
    claims = LicenseClaims(jti=uuid4(), hospital_id=args.hospital_id, hospital_name=args.hospital_name,
                           modules=args.modules, iat=now, nbf=args.starts_at or now, exp=args.expires_at)
    if claims.exp <= now:
        parser.error('Expiry must be in the future')
    token = jwt.encode(claims.model_dump(mode='json'), args.private_key.read_text(), algorithm='RS256')
    with args.output.open('x') as target:
        target.write(token + '\n')
    print(json.dumps({'license_id': str(claims.jti), 'hospital_id': str(claims.hospital_id), 'modules': claims.modules, 'expires_at': claims.exp}))


if __name__ == '__main__':
    main()
