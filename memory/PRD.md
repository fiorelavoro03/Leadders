# PRD — Leadders

## Problem Statement (originale)
Consulente finanziario (cessione del quinto, Italia). Costruire "Leadders": il primo sistema
creditizio regolamentato, trasparente e GDPR-compliant per qualificare lead sulla cessione del
quinto, trasformando il mercato grigio dei lead in un'infrastruttura legale, tracciabile e tutelata.
Tagline: "Noi non vendiamo lead. Costruiamo il primo sistema in cui ogni contatto tra cittadino e
credito avviene con consenso esplicito, valutazione trasparente e tutela garantita."

## User Choices
- MVP: quiz pubblico + dashboard CRM interna (entrambi)
- Scoring/KO: completamente automatico secondo le regole del documento
- Integrazioni esterne (GHL, CCIAA/Cerved, webhook): rinviate a fase successiva (standalone ora)
- Autenticazione: nessuna per ora
- Lingua/brand: italiano, "Leadders". Loghi utente: non ancora caricati (placeholder Scale icon)

## Architecture
- Backend: FastAPI + MongoDB (motor). Motore deterministico in `/app/backend/scoring.py`.
  Endpoints: POST/GET/PATCH/DELETE `/api/leads`, `/api/stats`, `/api/pipeline`.
- Frontend: React 19 + Tailwind + shadcn/ui + framer-motion.
  - `/` Landing istituzionale (navy/oro) + Quiz Cialdini 8 step + schermata esito.
  - `/dashboard` CRM dark: KPI, pipeline kanban 10 stage, elenco lead, drawer dettaglio.

## Personas
- Cittadino: compila il quiz, riceve esito trasparente ed empatico.
- Consulente: gestisce i lead qualificati dalla dashboard CRM.

## Core Requirements (static)
- Soglie: netto min 700€, residuo vitale 611,87€, quinto max 20%, rata min 50€.
- Score categoriale 0-10 (Militare 10, Pubblico 9/8, Para-pub 7, Pensionato 9, Privato per
  dimensione+area, Cassa Edile/micro<5 = KO).
- Score assicurativo 0-100 con detrazioni e sblocco oblio oncologico; KO duri.
- Routing esito: qualificato / consolidamento / ad-agio (incubatore) / ko.
- Consenso GDPR esplicito obbligatorio (doppio check).

## Implemented (2026-06-03)
- Motore di scoring completo e verificato (4 percorsi esito) — 16/16 test backend.
- Quiz pubblico 8 step con principi di Cialdini, sub-domande condizionate, GDPR gate.
- Schermata esito con badge, score, simulazione rata/residuo, motivi KO.
- Dashboard CRM: KPI, pipeline kanban 10 stage, elenco lead con ricerca/filtro, drawer dettaglio
  (score, detrazioni, tag automatici, cambio stage con storico, note consulente, elimina).

## Implemented (2026-10-03) — Accesso Google + Sito/Chatbot aggiornabili
- Login Google (Emergent Auth) come accesso principale: solo email presenti in `users` (allowlist).
  Email/password resta come alternativa (collassabile). Cookie httpOnly `session_token` + JWT Bearer.
- Gestione utenti (solo admin): tab "Utenti" → autorizza/revoca consulenti (con o senza password), ruoli admin/consulente.
- Tab "Impostazioni" nel CRM: testi landing, chatbot (nome, saluto, tono, max frasi, istruzioni extra), soglie scoring.
  Salvate in `settings` (key=site), applicate subito a landing (`/api/settings/public`) e al prompt dell'agente.
- Test: iteration_4 (49/49 backend + E2E frontend).
- Code review (2026-10-03): sessione solo in cookie httpOnly (nessun token in localStorage), credenziali test da .env,
  key React stabili al posto degli indici. Non applicati (volutamente): refactor complessità scoring.py (motore verificato,
  rischio regressione), "is None" (idiomatico Python, falso positivo), dipendenze hook (import di modulo stabili).

## Implemented (2026-10-03, fase 2) — Richiami reali, scoring modulare, dati aziendali, anteprima
- Richiami automatici: `reminders` creati a fine chat per ogni finanziamento (richiamo = 4 mesi prima del rinnovo).
  Invio email via Emergent managed email (EMERGENT_EMAIL_KEY/EMAIL_FROM_NAME in backend/.env), SMS via Twilio REST
  (credenziali in Impostazioni → Notifiche, token mascherato). Cron giornaliero 9:00 Europe/Rome in `.emergent/crons.yml`
  → POST /api/cron/reminders (Bearer WEBHOOK_CRON_SECRET, idempotente su X-Webhook-Id). Tab "Richiami" nel CRM.
- Scoring: logica in `scoring.py`, tabelle/regole in `scoring_rules.py`; golden test (80k casi) `tests/test_scoring_golden.py`.
- Dati aziendali pluggable `company_data.py`: InfoCamere via Openapi.it (token in Impostazioni → Integrazioni),
  fallback stima AI. Endpoint test: /api/settings/test-email, test-sms, test-infocamere.
- Anteprima live della landing nel tab Impostazioni (`LandingPreview.jsx`).
- Test: iteration_5 (66/67; 1 flaky lockout pre-esistente).
- Code review 2 (2026-10-03): fix reale lockout login (il contatore tentativi non si azzerava mai dopo i 15 min → account
  "nonexistent" bloccato per sempre); password di test generata, non hardcoded; return dentro try in test-email/sms.
  Falsi positivi non applicati: XSS (DOMPurify già attivo), `is False` (intenzionale: None≠False), dipendenze hook. 67/67 test.

## Implemented (2026-10-03, fase 3) — Login 2FA Google Authenticator, dominio leadders.it
- Accesso CRM: **nome e cognome** (o email) + password → codice **Google Authenticator** (TOTP, pyotp/qrcode, issuer "Leadders CRM").
  2FA obbligatoria: al primo accesso il login mostra il QR (setup_required) e attiva l'app. Google OAuth rimosso dalla UI (endpoint resta).
  Admin: Gabriele Fiore / Mantide3 (ADMIN_NAME/ADMIN_PASSWORD in .env). Admin può azzerare l'Authenticator di un utente (tab Utenti).
- Rimosso il grafico telefono/mascotte dalla hero della landing.
- Dominio leadders.it collegato: fix API same-origin (api.js) + CORS echo origin (server.py).
- Test: 69/69 pytest (helper full_login con TOTP).

- Branding condivisione link (2026-10-03): title/meta description/Open Graph/Twitter card con logo Leadders (og-image.jpg 1200x630),
  favicon/apple-touch-icon/manifest, lang=it. Test iteration_6.

## Implemented (2026-10-03, fase 4) — Età precisa, intervista snella, login solo nome
- Chatbot: dopo l'importo chiede l'ETÀ ESATTA (numero, no fasce); importo a tagli piccoli (5-10…Oltre 50 mila); max 10-12 domande,
  micro-conferme, domande raggruppate, TFR/nucleo/delega solo se >30k. Età > 75 → KO (`ETA_MASSIMA` in scoring_rules, tag flag-eta-limite), `eta` nel lead e in LeadDetail.
- Login CRM SOLO nome e cognome (email rifiutata) + password + Authenticator; placeholder neutro.
  "Cambia password" nel header CRM (POST /api/auth/change-password); il seed non sovrascrive più una password cambiata dall'utente
  → in produzione l'admin può impostare "Mantide3" da solo senza toccare le secrets.
- Test: 85/85 pytest + iteration_7.

- Code review 3 (2026-10-03): auth context memoizzato, catch logout con log, props motion estratte in costanti
  (Login/Chat/ResultScreen). Non applicati: `is None/False` (idiomatico), dipendenze hook su import stabili, console.warn
  in craco.config.js (build tooling), refactor complessità (motore verificato). iteration_8.

## Security audit 2 (2026-10-05) — remediation
- CORS: allowlist esplicita `CORS_ORIGINS` (letta da .env con dotenv_values perché l'env di processo ha "*"), fallback regex solo leadders.it.
- CSRF: cookie SameSite=lax + middleware `csrf_guard`: mutazioni via cookie richiedono `X-Requested-With: XMLHttpRequest`
  (axios lo invia sempre). NB: l'ingress riscrive l'header Origin → non usare Origin per i controlli.
- Google login → stesso step TOTP (`_mfa_step`). SSRF: `openapi_base_url` solo https su openapi.it (`_safe_base`).
- Hardening: seed admin fail-closed (no default), segreti mascherati visibili solo all'admin. Test 87/87.

## Implemented (2026-10-05) — Agente esterno verifica azienda in tempo reale
- In chat, appena il cliente nomina l'azienda: `agent.detect_company` → `company_data.analyze` (InfoCamere o stima AI con
  cassa_integrazione/crisi/procedure/licenziamenti/criticita/domande_consigliate) → salvato in `chat_sessions.azienda_analysis`
  e iniettato nel prompt (`company_context`): il bot approfondisce con tatto, mai KO automatico.
- Scoring `_apply_company_analysis`: `criticita_azienda`, tag flag-azienda-criticita, stage "Valutazione Manuale" se qualificato.
- LeadDetail: box "Da verificare" + Stato/CIG/Procedure.

- Code review 4 (2026-10-05): `saved` definito in ogni percorso (settings_put), `_apply_company_analysis` scomposta in
  `_company_criticita`; XSS già coperto da DOMPurify (commento esplicito). Hook deps/complessità restanti = falsi positivi o rinviati.

## Implemented (2026-10-05, fase 5) — Vista Oggi, Attività, Email nuovo lead, Ricerca web azienda
- `activities.py` + endpoint /api/today, /api/leads/{id}/activities, /api/activities/{id}; tab "Oggi" (default) `TodayPanel.jsx`;
  `LeadActivities.jsx` nel drawer (chiamate/appuntamenti/follow-up con esito, done, in ritardo).
- Email immediata al consulente a ogni nuovo lead (`_notify_new_lead`, switch notifiche.email_nuovo_lead).
- `company_news.py`: Tavily news + Claude → merge in azienda_analysis (criticita, sintesi_web, fonti_web) quando
  integrazioni.tavily_api_key è impostata (Impostazioni → "Ricerca web e notizie"); test endpoint /api/settings/test-web-search.

## Implemented (2026-10-05) — Scheda cliente a schema nel dettaglio lead
- `SchedaCliente.jsx`: riepilogo domande-filtro per tipologia (Privato / Pensionato / Pubblico) con Sì/No colorati e n.d.,
  letto da `lead.structured`. Extraction: aggiunti contratto.mansione/orario; prompt chiede la mansione con lo stipendio.
- Nota produzione: ADMIN_PASSWORD nelle secrets è ancora la vecchia; l'utente può cambiarla dal CRM (tasto Password) o dalle secrets.

## Security audit 3 (2026-10-16)
- CONDITIONAL PASS: nessun critico/alto. Aperti: SEC-001 MEDIO chat pubblica senza bot-challenge/cap (costo LLM, lead finti);
  SEC-002 BASSO X-Forwarded-For spoofabile per rate limit/lockout (lockout non per account). Hardening: password admin seed, quota SMS.

## Implemented (2026-10-16) — Cookie, chatbot interattivo, sito acchiappo
- `CookieBanner.jsx` (Accetta/Rifiuta/Personalizza, localStorage `leadders_cookie_consent`, evento `open-cookie-settings`) + pagina `/cookie-policy`.
- Chat: saluto con [OPZIONI] (motivo liquidità), barra progresso, prompt con opzioni obbligatorie su ogni domanda chiusa
  (categoria, fasce, dipendenti, anno assunzione, invalidità, CRIF…), fallback Sì/No lato server; età resta numero libero.
- Sito acchiappo `/prestito` (`Acchiappo.jsx`, brand provvisorio "QuintoSubito", stile arancio/stone) configurabile da Impostazioni
  → "Sito acchiappo"; `chat/start {source}` → lead `source="acchiappo"` con badge in pipeline e dettaglio; brand sostituito nel saluto/prompt.
- Test: iteration_13 (7/7 nuovi + 80/80 regressione). Fix testing agent: campo `acchiappo` in `SettingsUpdate`.

## Implemented (2026-10-16, fase 2) — Anti-abuso, dominio acchiappo, drag&drop, WhatsApp
- `abuse.py`: header browser obbligatori su chat, honeypot `website`, tetti giornalieri (settings `limiti`) per IP/globale/sessione,
  intervallo min 1.5s, IP reale = hop prima dei `TRUSTED_PROXY_HOPS` (env, default 2: Cloudflare+LB). Login: lockout anche per account.
  CRM → Impostazioni → "Protezione anti-abuso chat" con contatori (`/settings/usage`).
- `acchiappo.dominio`: `RootPage` mostra il sito acchiappo su "/" quando l'hostname coincide; `/leadders` = Home sempre.
- Pipeline: drag & drop HTML5 delle card tra stage (PATCH stage + toast).
- WhatsApp: `send_whatsapp` Twilio (settings `whatsapp_cliente`, `twilio_whatsapp_from`, `nome_consulente`, `fascia_richiamo`),
  invio automatico a fine intervista se attivo; ResultScreen mostra nome consulente/tempi e bottone wa.me verso il telefono consulente.
- Test: iteration_14 (17/17 nuovi, 80/80 + 7/7 regressione). Fix post-test: client_ip usava l'ultimo hop (= load balancer).

## Security audit 4 (2026-10-16, post anti-abuso)
- CONDITIONAL PASS. SEC-002 (lockout account) chiuso. SEC-001 restante giudicato MEDIO per spoof XFF: falso positivo verificato
  (indice dalla fine della catena; test curl con XFF falsi → stessa chiave IP). Hardening applicati: `CF-Connecting-IP` preferito
  in `client_ip`, cron `/api/cron/reminders` fail-closed se `WEBHOOK_CRON_SECRET` manca. Resta aperto (accettato): nessun CAPTCHA;
  il tetto globale giornaliero limita comunque la spesa massima.

## Implemented (2026-10-16, fase 3) — Chatbot "macchina perfetta" solo CQS/Delega
- Nuovo SYSTEM_PROMPT in `agent.py`: tratta SOLO cessione del quinto e delega (PP solo come finanziamento in corso da rilevare);
  rifiuta altri prodotti in una riga. Flusso scriptato identico al foglio "Domande filtro": apertura A1-A4 (motivo, importo,
  età numerica, categoria) → percorso Privato P1-P13 / Pensionato N1-N8 / Pubblico S1-S13 (incl. TFR, mansione, orario,
  reddito nucleo, anni alla pensione) → contatti → consenso → [FINE_INTERVISTA]. Una domanda per messaggio, opzioni su tutto.
  Extraction aggiornata per le nuove fasce (durata, rata, nucleo, anni pensione, TFR, CRIF).
- Test iteration_15: 2 interviste complete (privato, pensionato) + off-topic, 87/87 regressione. Documenti strategici utente
  (pitch, ecosistema): brand B2C separato (fatto: /prestito), lead Gold/Silver/Bronze, pipeline Nuovo→Contattato→In delibera→Erogato,
  notifiche SMS/WhatsApp consulente, routing regionale, pixel Meta/Google, dashboard banche → backlog.

## Implemented (2026-10-17) — Pipeline pitch, tier Gold/Silver/Bronze, simulatore rata
- Stage: Nuovo → Contattato → In delibera → Erogato / Perso (+ Valutazione Manuale, Non Fattibile KO); migrazione automatica allo
  startup (`STAGE_MIGRATION`). Esito finale (`OutcomeDialog`): importo+banca per Erogato, motivo per Perso → `lead.esito_finale`.
- `tier` in `evaluate_full` (gold pubblico/militare/pensionato; silver privato ≥50 dip o spa; bronze altri; None se KO); badge
  `TierBadge` in pipeline/elenco/dettaglio; pipeline ordinata per tier. Limite sessioni/IP alzato a 40 (CGNAT).
- `simulazione` (TAN 6.5%, 60/84/96/120 mesi, piano consigliato ≤ rata max, importo max 120 mesi) in ResultScreen con disclaimer.
- Golden snapshot rigenerato (solo nomi stage). Test iteration_16: 87/87 regressione + suite nuova; fix importo non numerico.

## Implemented (2026-10-17) — Ottimizzazione mobile
- Dashboard: header compatto (icone), tabs scrollabili in-container (`.no-scrollbar`), KPI compatti, pipeline colonne 85vw snap,
  tabelle overflow-x-auto, drawer overflow-x-hidden, Settings min-w-0. Chat: altezza mobile min(540px, 100dvh-6rem), chip ≥44px,
  input 16px, safe-area, viewport-fit=cover, toast con dettaglio errore. Test iteration_17: 0 overflow su tutte le pagine/tab.

## Implemented (2026-10-30) — Sezione Criticità aziendali
- `criticita.py` + tab "Criticità" (badge con conteggio aperte): elenco lead con problemi azienda (crisi/CIG/procedure/perdite),
  stati aperta → in_verifica → fattibile/non_fattibile; admin assegna il consulente (select), note, decisione (admin o assegnato);
  fattibile → stage Nuovo, non fattibile → Non Fattibile KO. Endpoint GET /api/criticita, PATCH /api/leads/{id}/verifica-azienda.
  Fix: `_NEUTRAL` includeva solo alcune negazioni ("nessuna" veniva contata come criticità). Lead demo: Luca Verdi / Acciaierie Demo SpA.

## Simulazioni (2026-11-05) — 100 clienti virtuali vs chatbot reale
- `tools/simulate.py` (persona realistiche, risponde con i chip; source=`simulazione`). 103 interviste complete, 108 lead nel CRM.
- Qualità bot: 0 messaggi con più domande, 0 messaggi >280 caratteri, chip su tutte le domande chiuse; aperte solo età/azienda/
  contatti/nascita/inizio finanziamento. Turni medi: privato 24.6, pubblico 23.4, pensionato 15.2. Esiti: 78 qualificati,
  15 valutazione manuale, 10 KO (tutti over 75 o CRIF/precario coerenti). 8 lead con criticità aziendali.
- Fix emersi: 500 su errore LLM → ora 503 con messaggio italiano e rollback lato chat (iteration_20, 99/99);
  tetto messaggi/sessione 30 → 45 (privati con 2 finanziamenti superavano 30).
- Nota: la Universal Key ha raggiunto il "Daily spend limit" durante il run (26 simulazioni rifatte dopo ricarica).

## Implemented (2026-11-05) — Generatore simulazioni in-app
- Causa segnalazione "non ci sono le simulazioni su leadders.it": generate nel DB preview, non produzione. Ora: `simulatore.py` +
  pannello "Simulazioni clienti" in Impostazioni (admin): Genera N (1-150, in background, ASGI in-process sul bot reale),
  stato con polling, Elimina simulazioni. Endpoint /api/admin/simulazioni GET/POST/DELETE. Test iteration_21.

## Implemented (2026-11-09) — Redesign visivo (design_guidelines.json)
- Sistema: DM Sans body, Plus Jakarta display, Instrument Serif accenti, JetBrains Mono metriche; classi `ld-*` (obsidian, grid,
  glass, ring, shadow) e `crm-*` (canvas #07090E, surface, kpi). Landing Home riscritta (hero bento, steps, visione, footer),
  Chat widget dark emerald, ResultScreen dark, Login glass, Dashboard "command center" (saluto, KPI, tabs pill, kanban),
  QuintoSubito terracotta/navy + Outfit. Test iteration_23 (frontend regressione).

## Implemented (2026-11-09) — Palette blu/bianco (richiesta utente, sostituisce il verde)
- Landing chiara `ld-paper` + griglia blu, titolo serif gradiente blu, CTA blu-700, sezione chat su navy #0B1220, card `ld-card-light`;
  chat widget bianco (bolle blu/bianche, chip bordo blu), ResultScreen bianca, Login glass su navy, cookie bottoni blu,
  CRM navy #070C18 con accenti blu/sky. Test iteration_24.

## Backlog / Prossimi passi (P0/P1/P2)
- Utente: inserire API key Tavily (app.tavily.com, gratuita) per attivare la ricerca web reale.
- P1: Vista "Oggi", attività/follow-up per lead, email al consulente a nuovo lead, drag&drop pipeline, nurturing KO.
- P1: Inserire credenziali Twilio e token Openapi.it reali (utente) e verificare invii.
- P1: Integrazione GHL (tag, custom fields, workflow WF-01..WF-10) e webhook CCIAA/Cerved.
- P1: Autenticazione consulente (quando richiesta).
- P2: Sistema referral, nurturing automatizzato, sub-domande militare (corpo) e CIG date complete.
- P2: Caricamento loghi brand utente.
- P2: Export CSV / reportistica, drag-and-drop pipeline.

## 2026-06 — Hero interattivo + motion
- Hero: pannello immagine sostituito da **HeroSimulator** (slider importo/durata, profilo, rata animata, badge fluttuanti); blob colorati animati, particelle, reveal a cascata, sottolineatura disegnata su "60 secondi", KPI a card con gradiente.
- Chat: avatar con mascotte brand (MASCOT) al posto dell'icona Bot.
- CookieBanner: card bianca con barra gradiente blu, pill buttons, griglia preferenze.

## 2026-06 — Testimonianze, mascotte animata, simulatore→chat
- Testimonials.jsx: carousel auto-slide con stelle sotto "Come funziona".
- Chat avatar: blink + nod mentre l'assistente scrive (prop typing).
- POST /api/chat/start accetta `prefill {importo, durata_mesi, profilo}`: il saluto riepiloga i dati e la history contiene un messaggio utente così il bot non li richiede. Home rimonta Chat (key) al click sulla CTA del simulatore.

## 2026-06 — Logo, PDF, Recensioni, Confetti, Wizard hero
- Logo: utente ha RIFIUTATO il logo SVG generato → ripristinato il webp originale (LOGO in brand.js). Non riproporre.
- GET /api/leads/{id}/scheda.pdf (reportlab, scheda_pdf.py) + bottone lead-pdf-button nel drawer.
- settings.recensioni {attive, lista[]} editabile da Impostazioni (RecensioniEditor), esposto in /settings/public, Testimonials legge da lì. Max 30.
- ResultScreen: canvas-confetti + CountUp se esito qualificato.
- HeroSimulator riscritto a wizard 3 tocchi (profilo→importo→durata→rata), senza slider (utente non gradiva).
- iteration_25: tutto pass, fix gdpr_consent booleano nel PDF.

## 2026-06 — Restyle "troppo bianco" + no corsivo
- Rimosso Instrument Serif/italic ovunque (font import e classe eliminati). Utente NON vuole corsivo/serif.
- Landing: sfondo azzurro (ld-paper gradiente), trust bar blue-700, steps/chat/footer navy #0A1F4E, testimonials gradiente blu con card bianche, vision azzurro.
- CRM/Login: palette navy (#0A1736 canvas, #0F1E3F surface, #15275A surface-2, bordi #1F3566), accent 217 91% 50%; fix contrasti segnalati da iteration_26; GDPR box tollera gdpr_consent booleano.

## 2026-06 — Redesign Neobank (richiesta utente dettagliata)
- Base bianca/neutra, bordi sottili, angoli micro-arrotondati (rounded-lg/xl), tipografia light per i body, titoli bold lineari. Nessun serif, nessun fondo colorato pesante.
- Poi aggiunti (su richiesta): mesh gradient soffusi (.nb-mesh/.nb-mesh-soft), glassmorphism (.nb-glass con bordo gradiente), glow dietro widget (.nb-glow), bottoni gradiente (.nb-btn), opzioni con bordo gradiente attivo (.nb-opt). Tutto in index.css.
- Applicato a Home, HeroSimulator, Chat, ResultScreen, Testimonials, CookieBanner, Login. CRM dashboard resta navy (non toccato in questo pass).

## 2026-06 — Profondità/Rhythm pass
- nb-glass: bordo 1px gradiente ad alto contrasto (#1D4ED8→#38BDF8→#CBD5E1) + ombra/glow; nb-opt bordo gradiente netto, feedback :active scale .975 (tap nativo).
- Raggio uniforme 12px (rounded-xl) su tutti i box/input/bottoni pubblici e login.
- Steps e Vision come card glass separate (gap 5/6), sezioni py-28/40, gerarchia tipografica marcata (numero 01/02/03, titoli 2xl).
- Chat: transizioni bolle 140ms, chip 48px con padding generoso.

## 2026-06 — Security audit #3 (fix applicati)
- SEC-001: scheda_pdf.py escape HTML di tutti i valori lead prima di Paragraph (reportlab markup injection/SSRF).
- SEC-003: DELETE /api/leads/{id} ora require_admin.
- Hardening: header HSTS, X-Frame-Options DENY, nosniff, Referrer-Policy, Permissions-Policy nel middleware.
- Non fatto (accettato/low): cf-connecting-ip fidato (ingress Cloudflare); enrollment TOTP al primo login.

## 2026-06 — Automazione follow-up (iteration_28)
- outbound.py: webhook firmato HMAC (X-Leadders-Signature), SMS consulente, CAPI Meta/GA4/TikTok (hash SHA-256), dispatch parallelo via asyncio.create_task dopo _finalize e su lead parziale; safe_public_url guard SSRF (https + IP pubblico).
- Lead parziale: POST /api/chat/contatto (exit intent/inattività, RecuperoForm.jsx) + regex cellulare in chat_message → session.contatto_parziale; _finalize fonde il lead parziale (stesso id) quando la chat viene completata.
- Cron /api/cron/recupero ogni 10 min (crons.yml) → WhatsApp/SMS recupero (settings.recupero, richiede Twilio).
- Tracking.jsx: pixel caricati solo con consenso marketing; eventi Lead/Contact con event_id dedup CAPI. Settings sezioni Webhook/Recupero/Tracking.
- Agent A2b: chiede cellulare subito dopo importo.
- Bug fix da testing: payload.text (non .message); guard webhook non più openapi-only; fbq snippet ufficiale; validazione telefono; badge "Da richiamare" e scheda parziale.

## 2026-06 — Security audit #4 (fix)
- SEC-001: /api/chat/contatto ora require_browser + honeypot + cap 10/IP/giorno + 300 globali + max 2 lead parziali/numero/24h; recupero invia solo se contatto_parziale.consenso=True (form esplicito; il numero catturato via regex in chat NON riceve messaggi automatici), max 2 invii per numero, max_per_run 25.
- SEC-002: webhook con IP pinnato (_PinnedTransport, SNI/Host preservati), follow_redirects=False.
- Hardening: page_url solo https, event_id alfanumerico; CAPI tronca UA.
- Residuo accettato: cf-connecting-ip fidato (origin dietro Cloudflare).

## 2026-06 — Performance pass + alert push consulenti
- App.js: route lazy (Home/Dashboard/Login/Acchiappo/CookiePolicy/AuthCallback) con Suspense; RootPage lazy. Font Google via <link preload/stylesheet media=print onload> non bloccante (rimosso @import da index.css). Immagini unsplash ridotte (w=1000/1200, auto=format) e loading=lazy.
- LeadAlerts.jsx (header CRM): polling 20s /api/leads?limit=5 → toast con "Chiama", beep, Notification API browser se tab in background (permesso richiesto dal bottone "Alert lead"). list_leads accetta limit.

## 2026-06 — CRM Light Mode (Command Center)
- Dashboard non più .dark: canvas #F8FAFC, superfici bianche con bordo rgba(15,41,74,.08) e ombra 0 4px 20px -2px; testi #090D16 / #475569; raggio 16px (12px interni); tab a pulsanti con hover/active scale; KPI tabular-nums; badge tinte soft (…-50/…-700). Sostituzioni token su Dashboard, LeadDetail, SettingsPanel, Criticita, Today, Simulazioni, Users, SchedaCliente, OutcomeDialog, TierBadge, RecensioniEditor, LeadAlerts, ProtectedRoute, ChangePasswordDialog, LandingPreview.
- iteration_30: fix RemindersPanel light, logo header senza invert, CriticitaPanel amber-900, hover tab, bottoni bg-accent text-white, LandingPreview chiara.

## 2026-06 — Code quality pass
- scheda_pdf.build() scomposto in _header/_rows_*/_footer. Ruff F401/F841 puliti. Keys stabili (RecensioniEditor _k uuid, Testimonials, CookiePolicy). console.warn rimosso; catch vuoti ora loggano in dev e gestiscono 401. Hook deps: ESLint del progetto (CI build) non segnala exhaustive-deps; segnalazioni esterne erano setter/import stabili. localStorage usato solo per preferenze non sensibili (consenso cookie, toggle alert) — accettato.

## Code Quality pass (giugno 2026) — testing_agent iteration_31: nessuna issue
- `scheda_pdf.build()` scomposta in helper (`_header`, `_rows_*`, `_footer`); ruff pulito (F-rules).
- Chat: `formatMd` verificata (escape + DOMPurify, solo `<strong>`); payload XSS non eseguiti.
- Key stabili in RecensioniEditor (`_k` solo UI, strippato dal backend) e Testimonials; catch vuoti rimossi in Tracking/LeadAlerts.
- Backlog qualità (P2): refactor `Chat.jsx`, `LeadDetail.jsx`, `outbound.capi`, `_finalize`, `_notify_new_lead`; revisione mirata hook dependencies (auth, Dashboard, RootPage); type hints backend.
- Nota test: prima della suite pytest completa azzerare `usage_daily` e riavviare il backend (rate bucket in-memory).

## Conformità InRegola (in preview, NON pubblicato)
- PostHog avviato solo con consenso "Statistici" (index.html); revoca cancella cookie/LS `ph_`.
- Nuova pagina `/privacy` (PrivacyPolicy.jsx), `LegalFooter` su home, /prestito, /login, cookie-policy, privacy; link privacy in chat, RecuperoForm, banner.
- Dati legali centralizzati in `frontend/src/lib/legal.js` con segnaposto [DA COMPILARE] (anche in PrivacyPolicy.jsx tabella fornitori/trasferimenti e in public/.well-known/security.txt).
- Font self-hosted in public/fonts; source map disattivate nel build; security.txt (Expires 2027-11-12, da rinnovare ogni anno).
- API: X-Frame-Options SAMEORIGIN + CSP Report-Only. Header sulle pagine HTML: non impostabili dal codice (hosting piattaforma).
- DNS (IONOS): SPF ok, DMARC p=none senza rua: da modificare dall'utente.
- Aperto: CAPI server-side non rispetta consenso marketing (audit SEC-001).
