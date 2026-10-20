# Backend — modele, endpoint-uri, servicii

## Modele principale (`models.py`)
- `Tenant`, `TenantSettings` — firma + config per firmă (chei API criptate cu `services/crypto.py`, AES-256-GCM)
- `Invoice` — facturi primite (`tip_factura=primita`, cheltuieli) și emise (`tip_factura=emisa`, venituri). Câmpuri cheie: `categorie_cheltuiala` (dedusă automat de Gemini), `deductibility_pct` (50/100/null="în așteptare", relevant pt. combustibil — vezi flux mai jos), `status_saga`, `qr_code_base64` (EPC069-12, generat la extragere). `UniqueConstraint(tenant_id, cui_furnizor, numar_factura)` — **Anti-Duplicate Shield**, verificare aplicație în `main.py:_verifica_duplicat()` ÎNAINTE de insert (mesaj prietenos), constraint-ul DB e ultima linie de apărare.
- `Task` — task-uri din voce/text/screenshot (WhatsApp sau Shortcut iOS)
- `User` — auth aditiv (bcrypt + JWT, `services/auth.py`)
- `MonitoredCompany` — Management Firme (profil propriu + competitori „Stalker Fiscal")
- `CashLedger` — Registru de Casă virtual (numerar, nu prin bancă); sold **calculat live**, niciodată stocat
- `BankConnection`, `BankAccount`, `BankTransaction`, `Payment` — Open Banking (Salt Edge), vezi `03-SALTEDGE.md`
- `DebugRequestLog` — jurnal brut al fiecărui request de ingestie (Twilio/Shortcut), sursă pt. pagina „Debug" din GUI

## Fluxuri cheie
### Ingestie factură (WhatsApp/Twilio sau upload manual)
`main.py:_creeaza_si_inregistreaza_factura()` — punct comun. Verifică duplicat → salvează → înregistrează în Oblio → dacă `categorie_cheltuiala == "combustibil"`, `deductibility_pct = None` (în așteptare), altfel `100`.

### Confirmare deductibilitate (combustibil)
User răspunde "50" sau "100" pe WhatsApp → `main.py:_proceseaza_text_twilio()` detectează răspunsul → `_rezolva_deductibilitate_pendinte()` aplică la ultima factură combustibil în așteptare. **Sau** direct din GUI, tabelul de Facturi are butoane 50%/100% doar pt. combustibil în așteptare (`invoice-deductibility-cell.tsx`), care cheamă `PATCH /api/v1/invoices/{id}/deductibility`.

### Registru de Casă (voce/text WhatsApp)
Detectare euristică pe cuvinte cheie (`lei`, `cash`, `casă` etc.) → `extrage_comanda_casa()` (Gemini structured output) → `services/cash_ledger.py:proceseaza_comanda_casa()`. Sold = SUM(încasări) - SUM(plăți), calculat live la fiecare citire.

### Plată automată PIS (Salt Edge)
Vezi `03-SALTEDGE.md` — flux complet documentat separat, e cea mai complexă parte.

## Endpoint-uri (grupate, nu exhaustiv — vezi `/docs` Swagger pt. listă completă)
- `/api/v1/extract-invoice`, `/api/v1/create-invoice`, `/api/v1/invoices` — facturi
- `/api/v1/tasks`, `/api/v1/tasks/{id}/toggle` — task-uri
- `/api/v1/chat`, `/api/v1/ask` — AI Copilot (chat financiar + tool calling `create_invoice`)
- `/api/v1/calendar/analytics`, `/api/v1/fiscal/simulate` — Cashflow Calendar + simulator fiscal
- `/api/v1/expenses/by-category` — widget dashboard
- `/api/v1/cash-ledger/*` — Registru de Casă
- `/api/v1/companies/*` — Management Firme (onboard CUI real ANAF, stalker fiscal mock)
- `/api/v1/bank/*`, `/api/v1/payments/*`, `/webhook/saltedge` — Open Banking
- `/api/v1/auth/register`, `/api/v1/auth/login` — auth aditiv
- `/api/v1/billing/checkout` — Stripe (mock)
- `/api/v1/admin/*` — panou `/dev-admin` (CRUD facturi, toggle mock/real, log viewer, preview SAGA)
- `/twilio-webhook`, `/webhook/whatsapp` — canale de ingestie WhatsApp (Twilio = activ, Meta = mock)

## Servicii externe (`services/`)
Fiecare urmează patternul Mock Engine (vezi `01-ARHITECTURA.md`). Notabile:
- `services/ai.py` — toate apelurile Gemini (extragere factură, task din voce/imagine, chat copilot, extragere comandă casă), toate cu `response_schema` Pydantic strict
- `services/qr.py` — generare QR EPC069-12 (SEPA credit transfer), stocat ca data-URI base64 direct în DB
- `services/fiscal.py` — reguli fiscale România 2026 (prag TVA, impozit microîntreprindere, simulare optimizare)
- `services/crypto.py` — AES-256-GCM pt. chei API per-tenant stocate în DB (Oblio email/secret etc.)
- `services/saltedge_client.py` — Open Banking, vezi `03-SALTEDGE.md`

## Reguli de dezvoltare respectate în tot codul
- Restart backend obligatoriu după orice edit în `.py` (uvicorn rulează **fără** `--reload`) — altfel codul vechi rămâne activ silențios (bug frecvent întâlnit în sesiune).
- `create_all()` creează tabele noi doar dacă modelul e IMPORTAT (înregistrat în `SQLModel.metadata`) înainte de apel — `import models` explicit dacă rulezi `init_db()` izolat într-un script.
- Migrări pe tabele existente: manual, prin `psql` (`ALTER TABLE ...`), nu Alembic.
