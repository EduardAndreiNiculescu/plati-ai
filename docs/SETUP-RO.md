# Plăți AI — MVP Backend

Automatizează fluxul financiar pentru IMM-uri: interceptează facturi de pe WhatsApp,
folosește Gemini pentru OCR/structurare, le salvează într-o bază de date Multi-Tenant
(PostgreSQL) și le trimite în Oblio.

Sistemul e complet funcțional **acum**, cu o arhitectură de mocking inteligentă —
poți testa tot fluxul cap-la-cap fără credențialele reale de Oblio, Open Banking sau
chiar WhatsApp Business (care sosesc ulterior).

## Structură

```
plati-ai/
├── main.py                 # FastAPI app, webhook WhatsApp, pipeline procesare
├── models.py                # SQLModel: Tenant, TenantSettings, Invoice
├── schemas.py                # Scheme Pydantic (Structured Output Gemini)
├── config.py                  # Settings (.env)
├── database.py                # Engine + sesiune async Postgres
├── scheduler.py               # APScheduler (Feature C)
├── services/
│   ├── ai.py                  # Gemini: extragere facturi + Chat AI (NL -> SQL)
│   ├── oblio.py                # OblioClient (mock + real)
│   ├── whatsapp.py             # Client Meta Cloud API (mock + real)
│   ├── stripe_client.py        # Placeholder link plată (Feature B)
│   └── crypto.py               # AES-256-GCM pentru cheile Oblio din DB
├── tasks/
│   └── cron.py                 # Alertă scadențe (Feature C)
├── scripts/
│   ├── seed_tenant.py          # Creează un tenant de test
│   └── test_webhook.py         # Simulează payload-uri WhatsApp
├── tests/
│   └── README.md               # Unde pui PDF-ul de test
├── requirements.txt
├── docker-compose.yml           # Postgres local
└── .env.example
```

## 1. Instalare

Necesită Python 3.11+.

```bash
cd plati-ai
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt
```

## 2. Bază de date locală (Docker)

```bash
docker compose up -d
```

Pornește un PostgreSQL pe `localhost:5432`, cu DB `plati_ai` (user/parolă: `postgres`/`postgres`),
exact ce așteaptă `DATABASE_URL` implicit din `.env.example`.

## 3. Configurare `.env`

```bash
copy .env.example .env
```

Apoi completează:

1. **`ENCRYPTION_KEY_B64`** (obligatoriu) — generează cu:
   ```bash
   python -c "import base64, os; print(base64.b64encode(os.urandom(32)).decode())"
   ```
2. **`GEMINI_API_KEY`** — cheia ta Gemini reală (disponibilă deja, spre deosebire de Oblio).
3. Restul rămân pe valorile mock (`OBLIO_MOCK=True`, `WHATSAPP_MOCK=True`) — asta permite
   testarea completă acum.

## 4. Seed tenant de test

```bash
python -m scripts.seed_tenant
```

Creează o firmă de test cu numărul WhatsApp `40712345678` (folosit de scriptul de test).

## 5. Pornește serverul

```bash
uvicorn main:app --reload
```

Verifică: `GET http://localhost:8000/health`

## 6. Testare end-to-end (fără credențiale WhatsApp reale)

**Feature A — Chat AI ("Cât am cheltuit luna asta?")**

```bash
python -m scripts.test_webhook text
```

**Flux complet factură (WhatsApp document → Gemini → DB → Oblio → Stripe link)**

1. Pune un PDF de test la `tests/sample_invoice.pdf` (vezi [tests/README.md](tests/README.md)).
   Cât timp `WHATSAPP_MOCK=True`, acesta e "descărcat" în locul apelului real către Meta.
2. Rulează:
   ```bash
   python -m scripts.test_webhook document
   ```
3. Verifică rezultatul salvat în DB:
   ```
   GET http://localhost:8000/tenants/{tenant_id}/invoices
   ```
   (`tenant_id`-ul e afișat de `scripts/seed_tenant.py`).

Toate acțiunile mock (WhatsApp trimis, Oblio înregistrat) apar logate în consola
serverului (`uvicorn`), cu prefixele `[WHATSAPP MOCK]` / `[OBLIO MOCK]`.

## Comutarea la producție (Oblio, Open Banking — disponibile luni)

- **Oblio**: setează `OBLIO_MOCK=False` în `.env`. Cheile Oblio (email + API key) se
  introduc **per-tenant**, criptat, în `TenantSettings` — vezi exemplul din
  `scripts/seed_tenant.py` (`services/crypto.py::encrypt`). Verifică/ajustează payload-ul
  din `services/oblio.py::_real_inregistreaza_cheltuiala` conform documentației Oblio API v2.
- **WhatsApp**: setează `WHATSAPP_MOCK=False` și completează `WHATSAPP_ACCESS_TOKEN` +
  `WHATSAPP_PHONE_NUMBER_ID` cu valorile reale din Meta Business Suite.
- **Open Banking**: încă neimplementat în acest MVP — punctul de extensie e marcat cu
  `TODO` în `config.py`, pentru reconcilierea automată a plăților din tabela `invoices`.
- **Stripe**: `services/stripe_client.py` e doar demonstrativ pentru investitori;
  înlocuiește cu SDK-ul `stripe` real când decideți integrarea definitivă.

## Note de arhitectură

- Toate operațiile I/O (Gemini, Oblio, WhatsApp, DB) sunt async (`httpx.AsyncClient`,
  SQLAlchemy async engine).
- Izolarea multi-tenant se face prin `tenant_id` pe fiecare tabelă + filtrare explicită
  în toate query-urile (inclusiv în cel generat de AI pentru Feature A, care e forțat
  să folosească `WHERE tenant_id = :tenant_id` și blocat pentru orice altceva decât
  `SELECT`).
- Cronul de scadențe (Feature C) rulează în procesul FastAPI via APScheduler. Pentru
  scalare mai mare, mută funcția din `tasks/cron.py` într-un worker Celery separat.
