"""Make the key that signs your own Android builds from one passphrase.

    ULTRON_SIGNING_PASSPHRASE=... python scripts/android_signing_key.py out.p12

Android installs an update only when it carries the same certificate as the app that is
there. Usually that means keeping a keystore file safe. Here the same passphrase gives
the same key and certificate each time, byte for byte, so a phone and one GitHub secret
are enough. Anyone with the passphrase can sign as you: treat it like the key itself.
Never change the numbers below: that would change everybody's certificate.

Needs ``cryptography`` 44 or newer.
"""

from __future__ import annotations

import datetime
import hashlib
import os
import sys
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import (
    BestAvailableEncryption,
    pkcs12,
)
from cryptography.x509.oid import NameOID

# The certificate is public, so a weak passphrase could be guessed from it.
MIN_LENGTH = 32
MIN_DIFFERENT = 12
ALIAS = "ultron"
_P256_ORDER = 0xFFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551
_UTC = datetime.timezone.utc


def check(passphrase: str) -> None:
    if len(passphrase) < MIN_LENGTH or len(set(passphrase)) < MIN_DIFFERENT:
        raise SystemExit(
            f"ULTRON_SIGNING_PASSPHRASE needs {MIN_LENGTH} or more random characters. "
            "Let a password manager make it, and keep a copy there."
        )


def make(
    passphrase: str,
) -> tuple[ec.EllipticCurvePrivateKey, x509.Certificate]:
    check(passphrase)
    seed = hashlib.scrypt(
        passphrase.encode(),
        salt=b"openultron android signing key v1",
        n=2**17,
        r=8,
        p=1,
        maxmem=2**28,
        dklen=48,  # 128 bits more than the order, so the remainder has no bias
    )
    key = ec.derive_private_key(
        int.from_bytes(seed, "big") % (_P256_ORDER - 1) + 1, ec.SECP256R1()
    )
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Ultron own build")])
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(1)
        .not_valid_before(datetime.datetime(2025, 1, 1, tzinfo=_UTC))
        .not_valid_after(datetime.datetime(2075, 1, 1, tzinfo=_UTC))
        .sign(key, hashes.SHA256(), ecdsa_deterministic=True)
    )
    return key, cert


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    passphrase = os.environ.get("ULTRON_SIGNING_PASSPHRASE", "").strip()
    key, cert = make(passphrase)
    password = os.environ.get("ULTRON_KEYSTORE_PASSWORD", "") or passphrase
    data = pkcs12.serialize_key_and_certificates(
        ALIAS.encode(), key, cert, None, BestAvailableEncryption(password.encode())
    )
    out = Path(sys.argv[1])
    out.touch(mode=0o600)
    out.write_bytes(data)
    print("Certificate SHA-256:", cert.fingerprint(hashes.SHA256()).hex(":"))


if __name__ == "__main__":
    main()
