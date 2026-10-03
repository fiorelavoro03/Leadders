"""Login Google tramite Emergent Auth: solo email già autorizzate nella collezione users."""
import httpx
from fastapi import HTTPException

SESSION_DATA_URL = "https://demobackend.emergentagent.com/auth/v1/env/oauth/session-data"


async def fetch_session_data(session_id: str) -> dict:
    async with httpx.AsyncClient(timeout=15) as http:
        r = await http.get(SESSION_DATA_URL, headers={"X-Session-ID": session_id})
    if r.status_code != 200:
        raise HTTPException(status_code=401, detail="Sessione Google non valida o scaduta")
    data = r.json()
    if not data.get("email"):
        raise HTTPException(status_code=401, detail="Email Google non disponibile")
    return data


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
