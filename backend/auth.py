"""Autenticazione JWT consulente Leadders."""
import os
import jwt
import bcrypt
from datetime import datetime, timezone, timedelta

JWT_ALGORITHM = "HS256"
ACCESS_TTL_HOURS = 12
MAX_FAILED = 5
LOCKOUT_MIN = 15


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
    except Exception:
        return False


def _secret() -> str:
    return os.environ["JWT_SECRET"]


def create_access_token(user_id: str, email: str) -> str:
    payload = {
        "sub": user_id, "email": email, "type": "access",
        "exp": datetime.now(timezone.utc) + timedelta(hours=ACCESS_TTL_HOURS),
    }
    return jwt.encode(payload, _secret(), algorithm=JWT_ALGORITHM)


def decode_token(token: str) -> dict:
    return jwt.decode(token, _secret(), algorithms=[JWT_ALGORITHM])


async def ensure_indexes(db):
    await db.users.create_index("email", unique=True)
    await db.login_attempts.create_index("identifier")


async def seed_admin(db):
    email = os.environ.get("ADMIN_EMAIL", "admin@leadders.it").lower()
    password = os.environ.get("ADMIN_PASSWORD", "changeme123")
    name = os.environ.get("ADMIN_NAME", "Consulente Admin").strip()
    name_key = " ".join(name.lower().split())
    existing = await db.users.find_one({"email": email})
    if existing is None:
        await db.users.insert_one({
            "email": email, "password_hash": hash_password(password),
            "name": name, "name_key": name_key, "role": "admin", "totp_enabled": False,
            "created_at": datetime.now(timezone.utc).isoformat(), "has_password": True,
        })
        return
    update = {"name": name, "name_key": name_key}
    # La password dall'env vale solo alla creazione o finché l'utente non la cambia dal CRM
    if not existing.get("password_changed_at") and not verify_password(password, existing["password_hash"]):
        update["password_hash"] = hash_password(password)
    await db.users.update_one({"email": email}, {"$set": update})
    # name_key per utenti creati prima del login con nome e cognome
    async for u in db.users.find({"name_key": {"$exists": False}}):
        await db.users.update_one({"_id": u["_id"]}, {"$set": {"name_key": " ".join((u.get("name") or "").lower().split())}})


def _expired(rec) -> bool:
    locked_until = rec.get("locked_until")
    return bool(locked_until) and datetime.now(timezone.utc) >= datetime.fromisoformat(locked_until)


async def check_lockout(db, identifier: str) -> bool:
    rec = await db.login_attempts.find_one({"identifier": identifier})
    if not rec:
        return False
    if _expired(rec):
        await db.login_attempts.delete_one({"identifier": identifier})
        return False
    return rec.get("count", 0) >= MAX_FAILED and bool(rec.get("locked_until"))


async def record_failed(db, identifier: str):
    rec = await db.login_attempts.find_one({"identifier": identifier})
    if rec and _expired(rec):
        rec = None
    count = (rec.get("count", 0) if rec else 0) + 1
    update = {"count": count}
    if count >= MAX_FAILED:
        update["locked_until"] = (datetime.now(timezone.utc) + timedelta(minutes=LOCKOUT_MIN)).isoformat()
    await db.login_attempts.replace_one({"identifier": identifier}, {"identifier": identifier, **update}, upsert=True)


async def clear_attempts(db, identifier: str):
    await db.login_attempts.delete_one({"identifier": identifier})
