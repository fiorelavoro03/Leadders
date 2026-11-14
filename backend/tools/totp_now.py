import asyncio, os, sys, pyotp
from dotenv import load_dotenv
load_dotenv("/app/backend/.env")
from motor.motor_asyncio import AsyncIOMotorClient

async def m():
    db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    await db.login_attempts.delete_many({})
    u = await db.users.find_one({"email": "fiorelavoro03@gmail.com"})
    print(pyotp.TOTP(u.get("totp_secret") or u.get("totp_pending_secret")).now())

asyncio.run(m())
