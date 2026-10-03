"""Autenticazione a due fattori TOTP (Google Authenticator) — obbligatoria per il CRM."""
import io
import base64
import pyotp
import qrcode
from datetime import datetime, timezone, timedelta
import jwt

import auth

ISSUER = "Leadders CRM"
MFA_TTL_MIN = 10


def create_mfa_token(user_id: str, purpose: str) -> str:
    payload = {"sub": user_id, "type": "mfa", "purpose": purpose,
               "exp": datetime.now(timezone.utc) + timedelta(minutes=MFA_TTL_MIN)}
    return jwt.encode(payload, auth._secret(), algorithm=auth.JWT_ALGORITHM)


def decode_mfa_token(token: str) -> dict:
    payload = auth.decode_token(token)
    if payload.get("type") != "mfa":
        raise ValueError("token non valido")
    return payload


def new_secret() -> str:
    return pyotp.random_base32()


def provisioning(secret: str, label: str):
    uri = pyotp.TOTP(secret).provisioning_uri(name=label, issuer_name=ISSUER)
    img = qrcode.make(uri, box_size=6, border=2)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return uri, "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def verify_code(secret: str, code: str) -> bool:
    code = (code or "").replace(" ", "").strip()
    return bool(secret) and len(code) == 6 and pyotp.TOTP(secret).verify(code, valid_window=1)
