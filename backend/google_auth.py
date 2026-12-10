"""Login Google (Emergent Auth DISATTIVATO nel deploy fuori da Emergent).

TODO deploy: implementare Google OAuth proprio (GOOGLE_CLIENT_ID /
GOOGLE_CLIENT_SECRET) oppure rimuovere endpoint e callback Google. L'endpoint
/api/auth/google/session resta attivo ma risponde 503 pulito; la pagina di
login non mostra alcun pulsante Google (solo email+password+TOTP).
Solo email già autorizzate nella collezione users.
"""
from fastapi import HTTPException

# URL Emergent storico — NON più usato (login Google disattivato), tenuto per tracciabilità.
SESSION_DATA_URL = "https://demobackend.emergentagent.com/auth/v1/env/oauth/session-data"


async def fetch_session_data(session_id: str) -> dict:
    # DISATTIVATO nel deploy fuori da Emergent: non chiamiamo più
    # demobackend.emergentagent.com. TODO deploy: implementare Google OAuth proprio
    # (GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET) oppure rimuovere endpoint e callback.
    raise HTTPException(
        status_code=503,
        detail="Accesso Google temporaneamente non disponibile: il login Google "
        "tramite Emergent è stato disattivato. Usa email e password.",
    )


async def resolve_user(db, data: dict) -> dict:
    email = data["email"].strip().lower()
    user = await db.users.find_one({"email": email})
    if not user:
        raise HTTPException(status_code=403, detail=f"L'account {email} non è autorizzato ad accedere al CRM")
    await db.users.update_one({"email": email}, {"$set": {
        "google_id": data.get("id"), "picture": data.get("picture"),
        "name": user.get("name") or data.get("name"), "last_login_google": True,
    }})
    return await db.users.find_one({"email": email})
