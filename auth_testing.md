# Auth testing (Emergent Google Auth + JWT) — Leadders

Google login: utente deve esistere in `db.users` (allowlist). Il backend scambia `session_id` su
`POST /api/auth/google/session` → risponde `{token, user}` (JWT) e setta cookie `session_token`.

## Test rapido senza Google (simulazione)
Non è possibile ottenere un session_id Google reale in automazione: testare
- `POST /api/auth/google/session` con session_id fasullo → 401
- login email/password → token JWT → endpoint protetti
- utenti: `GET/POST/DELETE /api/users` (solo admin)
- impostazioni: `GET /api/settings/public` (pubblico), `GET/PUT /api/settings` (PUT solo admin)

Credenziali in /app/memory/test_credentials.md
