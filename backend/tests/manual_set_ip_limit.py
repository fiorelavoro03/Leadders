# Helper: set limiti.max_sessioni_ip_giorno (usage: python manual_set_ip_limit.py 50 | 8)
import os, sys, requests
sys.path.insert(0, os.path.dirname(__file__))
from backend_test import full_login, ADMIN_NAME, ADMIN_PASSWORD, API

tok = full_login(requests.Session(), ADMIN_NAME, ADMIN_PASSWORD)["token"]
s = requests.Session(); s.headers.update({"Authorization": f"Bearer {tok}"})
cur = s.get(f"{API}/settings").json()["limiti"]
cur["max_sessioni_ip_giorno"] = int(sys.argv[1])
r = s.put(f"{API}/settings", json={"limiti": cur})
print(r.status_code, r.json().get("limiti"))
if len(sys.argv) > 2:
    for lid in sys.argv[2:]:
        print("DELETE", lid, s.delete(f"{API}/leads/{lid}").status_code, "GET after", s.get(f"{API}/leads/{lid}").status_code)
