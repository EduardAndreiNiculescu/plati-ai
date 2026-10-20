# Plăți AI — Arhitectură tehnică (handoff)

## Stack
- **Backend**: FastAPI (Python 3.11+) + SQLModel (SQLAlchemy async) + asyncpg + PostgreSQL local. Server: `uvicorn main:app`, port 8000.
- **Frontend**: Vite + React 19 + TanStack Router (file-based, `src/routes/`) + Shadcn UI + Tailwind v4 + TanStack Query. Locație: `GUI/shadcn-admin-main/`. Dev server port 5173. **NU e Next.js.**
- **DB**: PostgreSQL, `DATABASE_URL` în `.env`. Tabele create automat via `SQLModel.metadata.create_all()` la pornirea backend-ului (`database.py:init_db()`) — **nu Alembic**, migrări manuale prin `psql` pentru coloane noi pe tabele existente.
- **AI**: Google Gemini (`google-genai` SDK), structured output via Pydantic `response_schema`. `AI_PROVIDER=gemini` în config — a existat și un provider Ollama local (qwen2.5vl/qwen2.5-instruct), **eliminat** după ce s-a dovedit imprecis (halucina date/sume). Nu reintroduce fără cerere explicită.

## Structură foldere (`plati-ai/`)
```
main.py              — toate rutele API (~1700 linii, un singur fișier, nu router-e separate)
models.py            — toate modelele SQLModel (tabele DB)
schemas.py            — scheme Pydantic pt. Gemini structured output + validare payload
config.py            — Settings (pydantic-settings), citește .env
database.py           — engine + async session factory
scheduler.py          — APScheduler (cron-uri, vezi tasks/cron.py)
services/             — un fișier per integrare externă (Mock Engine incorporat — vezi mai jos)
GUI/shadcn-admin-main/ — tot frontend-ul (React)
docs/                 — acest folder
scripts/               — seed data, one-off scripts
```

## Multi-tenant (parțial)
Toate tabelele au `tenant_id`, dar **MVP-ul actual e single-tenant în practică**: `main.py:_tenant_implicit()` ia primul (și singurul) `Tenant` din DB pentru toate rutele `/api/v1/*` — nu se cere autentificare pe rutele vechi. Există `User`/JWT auth (`services/auth.py`) construit **aditiv** (register/login funcționează, emit token valid), dar **nu e impus** ca middleware pe rutele existente. Dacă produsul devine multi-tenant real, asta e primul lucru de schimbat: `_tenant_implicit()` trebuie înlocuit cu tenant rezolvat din JWT-ul cererii.

## Mock Engine — pattern folosit peste tot
Fiecare integrare externă (`services/oblio.py`, `whatsapp.py`, `resend_client.py`, `anaf_client.py`, `stripe_client.py`, `saltedge_client.py`) are un flag `settings.<nume>_mock: bool`. Când e `True` (implicit pt. majoritatea), NU se face niciun apel HTTP real — se simulează un răspuns plauzibil, determinist (seed pe input, ca aceleași date de test să dea mereu același rezultat), logat cu prefix `[X MOCK]`. Comutare live din `/dev-admin` (panou ascuns în GUI) sau direct în `.env`.

**Stare curentă a fiecărei integrări (2026-07-07):**
| Integrare | Mock? | Notă |
|---|---|---|
| Gemini (AI) | N/A, mereu real | Cheie reală în `.env` |
| ANAF (profil firmă) | **Real, mereu** | `services/anaf_client.py:obtine_firma()` bate direct webservice-ul oficial `webservicesp.anaf.ro` — gratuit, fără auth. Restul metodelor (financiare, IBAN trezorerie, căutare firme) rămân mock (sursa originală `demoanaf.ro` era blocată de Cloudflare, vezi „Decizii & constrângeri" mai jos). |
| Oblio | Mock | Așteaptă credențiale reale |
| WhatsApp (Meta Cloud API) | Mock | Fluxul REAL de WhatsApp merge prin Twilio Sandbox (canal separat, vezi mai jos), nu prin Meta |
| Twilio (WhatsApp Sandbox) | **Real** | Funcțional, testat live cu telefon real |
| Resend (email) | Mock | Așteaptă cheie API reală |
| Stripe | Mock | Placeholder, pt. billing-ul SaaS-ului nostru (nu al clienților) |
| **Salt Edge (Open Banking)** | **Real** (`SALTEDGE_MOCK=False`) | Vezi `docs/03-SALTEDGE.md` — cea mai complexă integrare, testată end-to-end cu plată reală reușită |

## Decizii & constrângeri importante (nu le contrazice fără să întrebi userul)
- **Nu s-a construit niciodată bypass pentru Cloudflare** (demoanaf.ro bloca orice acces programatic) — s-a migrat direct la webservice-ul oficial ANAF în loc.
- **Nu se pushează în git fără cerere explicită.**
- **AI_PROVIDER rămâne "gemini"** — Ollama local a fost testat și respins explicit de user pt. acuratețe.
- Auth (JWT) e **aditiv**, nu cuplat obligatoriu pe rutele vechi — decizie deliberată, nu bug.
