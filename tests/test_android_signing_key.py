"""The certificate must never change: phones refuse an update with another one."""

import importlib.util
from pathlib import Path

import pytest

pytest.importorskip("cryptography", minversion="44")
from cryptography.hazmat.primitives import hashes  # noqa: E402

_PATH = Path(__file__).parents[1] / "scripts" / "android_signing_key.py"
_SPEC = importlib.util.spec_from_file_location("android_signing_key", _PATH)
key = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(key)


def test_the_same_passphrase_gives_the_same_certificate_forever():
    _, cert = key.make("kT9xq2LmZ7wRb4VnY8cJd3HfGs6PaEu1Q0")
    assert cert.fingerprint(hashes.SHA256()).hex() == (
        "579120ffa2ea00b62c66add121751a5db8e089f5c704cb433fd49410d6327a76"
    )


@pytest.mark.parametrize("weak", ["", "short", "a" * 40])
def test_a_weak_passphrase_is_refused(weak):
    with pytest.raises(SystemExit):
        key.make(weak)
