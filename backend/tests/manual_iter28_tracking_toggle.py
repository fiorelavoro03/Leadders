"""Helper: imposta/ripristina tracking pixel IDs (arg: set|clear) e verifica lead creato dal frontend (arg: lead <id>)."""
import sys
import requests
sys.path.insert(0, "/app/backend/tests")
from backend_test import full_login, ADMIN_NAME, ADMIN_PASSWORD, API

s = requests.Session()
d = full_login(s, ADMIN_NAME, ADMIN_PASSWORD)
s.headers.update({"Authorization": f"Bearer {d['token']}"})
cmd = sys.argv[1]
if cmd == "set":
    print(s.put(f"{API}/settings", json={"tracking": {"meta_pixel_id": "123", "ga4_measurement_id": "G-TEST"}}).status_code)
elif cmd == "clear":
    print(s.put(f"{API}/settings", json={"tracking": {"meta_pixel_id": "", "ga4_measurement_id": "", "tiktok_pixel_id": "", "meta_capi_token": "", "ga4_api_secret": "", "tiktok_access_token": ""}}).status_code)
elif cmd == "lead":
    L = s.get(f"{API}/leads/{sys.argv[2]}").json()
    print({k: L.get(k) for k in ("parziale", "esito_algoritmo", "pipeline_stage", "contatto", "source", "history")})
elif cmd == "settings":
    g = s.get(f"{API}/settings").json()
    print({k: g[k] for k in ("webhook", "recupero", "tracking")})
