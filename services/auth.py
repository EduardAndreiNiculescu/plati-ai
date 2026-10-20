"""
Autentificare — hashing parole (bcrypt) + emitere/validare token JWT.

Notă arhitecturală: User/auth sunt un strat ADITIV peste sistemul existent —
register/login funcționează integral și emit token-uri valide, dar rutele deja
construite (facturi, task-uri, calendar fiscal etc.) folosesc încă
`_tenant_implicit()` din main.py (tenant unic hardcodat), nu cer încă token.
Cuplarea completă (fiecare request validat prin JWT) e o decizie separată,
ulterioară — nu s-a impus aici ca să nu rupem tot ce e deja funcțional.
"""
import uuid
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from config import settings


def hash_parola(parola: str) -> str:
    return bcrypt.hashpw(parola.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verifica_parola(parola: str, parola_hash: str) -> bool:
    return bcrypt.checkpw(parola.encode("utf-8"), parola_hash.encode("utf-8"))


def creeaza_token(user_id: uuid.UUID, tenant_id: uuid.UUID) -> str:
    expira_la = datetime.now(timezone.utc) + timedelta(hours=settings.jwt_expirare_ore)
    payload = {
        "sub": str(user_id),
        "tenant_id": str(tenant_id),
        "exp": expira_la,
        "iat": datetime.now(timezone.utc),
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algoritm)


def decodeaza_token(token: str) -> dict:
    """Ridică jwt.ExpiredSignatureError sau jwt.InvalidTokenError la token invalid/expirat
    — main.py le prinde și întoarce 401."""
    return jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algoritm])
