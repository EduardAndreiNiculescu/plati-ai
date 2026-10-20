# Plăți AI

**An AI back office for Romanian small businesses: forward an invoice on WhatsApp, and it is read, booked, scheduled for payment and pushed to your invoicing software.**

<p align="center">
  <img src="docs/media/dashboard.png" width="90%" alt="Plăți AI dashboard with demo data">
</p>

Small-business owners in Romania receive supplier invoices as WhatsApp photos, PDFs in email and screenshots, then re-type them into an invoicing tool and their banking app. Plăți AI takes the input wherever it arrives and does the boring part:

- **Invoice in, structured data out.** Gemini reads a photo or PDF and returns validated, structured fields (supplier, VAT ID, IBAN, amounts, VAT, due date) through Pydantic `response_schema`, so the model cannot return free text where a number belongs.
- **WhatsApp as the interface.** Send an invoice, a voice note (*"I paid the courier 60 lei in cash"*) or a screenshot of a bank SMS. Voice is transcribed locally with faster-whisper, and each message becomes an invoice, a task or a cash-ledger entry.
- **Money view.** "Safe to spend" balance (bank balance minus estimated taxes), a weekly invoice chart, a cashflow calendar with Romanian fiscal deadlines, the VAT registration threshold and dividend simulation, plus a cash ledger.
- **Open Banking (Salt Edge).** Connect bank accounts, sync transactions, and initiate payments to suppliers (PIS), tested end to end with a real payment.
- **AI Copilot.** Ask *"how much do I owe Dedeman this month?"*: the model writes a read-only SQL query against your tenant's data (only `SELECT` statements are executed) and answers in plain Romanian.
- **Company intelligence.** Company profiles from the official ANAF web service (VAT status, address, registration) by CUI.
- **Accountant hand-off.** SAGA export and email export.

## Architecture

```mermaid
flowchart LR
    WA[WhatsApp<br/>Twilio / Meta Cloud] --> API
    UP[Upload / email] --> API
    API[FastAPI<br/>main.py] --> AI[Gemini<br/>structured output]
    API --> WH[faster-whisper<br/>voice notes]
    API --> DB[(PostgreSQL<br/>SQLModel, multi-tenant)]
    API --> OB[Oblio<br/>invoicing]
    API --> SE[Salt Edge<br/>AIS + PIS]
    API --> AN[ANAF<br/>company data]
    SCH[APScheduler] --> API
    GUI[React 19 + TanStack Router<br/>shadcn/ui] --> API
```

**Mock engine.** Every external integration (`services/oblio.py`, `whatsapp.py`, `resend_client.py`, `anaf_client.py`, `stripe_client.py`, `saltedge_client.py`) has a `<NAME>_MOCK` flag. In mock mode it returns realistic fake responses, so the whole flow runs end to end before any partner credentials exist, and each integration is switched to live independently.

**Secrets at rest.** Tenant credentials for third-party services (e.g. Oblio API keys) are stored encrypted with AES-256-GCM (`services/crypto.py`), never in plain text.

| integration | status |
|---|---|
| Gemini (extraction, copilot) | live |
| Twilio WhatsApp sandbox | live, tested with a real phone |
| Salt Edge Open Banking | live, real payment tested |
| ANAF company profile | live (official free web service) |
| Oblio, Meta WhatsApp Cloud, Resend, Stripe | mock, waiting for credentials |

## Run it

Requirements: Python 3.11+, PostgreSQL (or `docker compose up -d`), Node 20+ for the GUI, a Gemini API key.

```bash
cp .env.example .env            # set GEMINI_API_KEY and a fresh ENCRYPTION_KEY_B64
docker compose up -d            # local Postgres
python -m venv venv && venv\Scripts\activate
pip install -r requirements.txt
python -m scripts.seed_tenant && python -m scripts.seed_demo_data
uvicorn main:app --reload       # API + Swagger at http://localhost:8000/docs

cd GUI/shadcn-admin-main && pnpm install && pnpm dev   # http://localhost:5173
```

On Windows, `run.bat` starts Postgres, the API and the GUI in one go. Try `POST /api/v1/extract-invoice` from Swagger with `tests/factura-demo.png` (a synthetic invoice).

## Docs

Detailed technical hand-off (Romanian): [`docs/00-INDEX.md`](docs/00-INDEX.md): architecture, backend flows, the Salt Edge integration and every real bug found, frontend and setup. Business overview: [`HANDOFF.md`](HANDOFF.md).

Known gaps, in priority order: Salt Edge callback signature verification (callbacks are rejected fail-closed until it is implemented, so syncing is manual), JWT auth not yet enforced on the legacy routes, and multi-tenancy that is modelled in every table but single-tenant in practice.

## Credits

The GUI is built on [shadcn-admin](https://github.com/satnaing/shadcn-admin) by Sat Naing (MIT, see `GUI/shadcn-admin-main/LICENSE`).

## License

MIT
