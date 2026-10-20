"""
Criptare AES-256-GCM pentru datele sensibile (chei API Oblio) stocate în DB.
"""
import base64
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from config import settings

_NONCE_SIZE = 12  # bytes, recomandat pentru GCM


def _get_key() -> bytes:
    key = base64.b64decode(settings.encryption_key_b64)
    if len(key) != 32:
        raise ValueError(
            "ENCRYPTION_KEY_B64 trebuie să decodeze la exact 32 de octeți (AES-256). "
            "Generează una cu: python -c \"import base64, os; print(base64.b64encode(os.urandom(32)).decode())\""
        )
    return key


def encrypt(plaintext: str) -> str:
    """Returnează un string base64 = nonce (12B) + ciphertext, gata de stocat în DB."""
    aesgcm = AESGCM(_get_key())
    nonce = os.urandom(_NONCE_SIZE)
    ciphertext = aesgcm.encrypt(nonce, plaintext.encode("utf-8"), associated_data=None)
    return base64.b64encode(nonce + ciphertext).decode("utf-8")


def decrypt(token: str) -> str:
    raw = base64.b64decode(token)
    nonce, ciphertext = raw[:_NONCE_SIZE], raw[_NONCE_SIZE:]
    aesgcm = AESGCM(_get_key())
    plaintext = aesgcm.decrypt(nonce, ciphertext, associated_data=None)
    return plaintext.decode("utf-8")
