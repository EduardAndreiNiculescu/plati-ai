# Referință exhaustivă — TOATE rutele din `main.py` (~2000 linii, un singur fișier)

Listă completă, în ordinea din fișier. Pt. detalii de model/servicii vezi `05-MODELE-SI-SERVICII-DETALIAT.md`; pt. Salt Edge vezi `03-SALTEDGE.md` (nu duplicat aici).

## Utilitare / sănătate
- `GET /health` — status + flags mock curente (oblio, whatsapp)
- `GET /tenants` — listă tenanți (utilitar demo/debug, găsește rapid tenant_id pt. Swagger)
- `GET /tenants/{tenant_id}/invoices` — facturi pt. un tenant explicit (utilitar testare)

## Indexare facturi cu `tenant_id` explicit (folosit din `/docs`, nu din GUI)
- `POST /tenants/{tenant_id}/invoices/upload` — upload fișier → Gemini → `_creeaza_si_inregistreaza_factura`
- `POST /tenants/{tenant_id}/invoices/manual` — JSON direct (fără fișier/Gemini)

## API v1 — facturi, tot ce ține de GUI cu tenant implicit (`_tenant_implicit()`)
- `POST /api/v1/extract-invoice` — extragere + generare QR EPC + salvare; loghează warning dacă lipsește IBAN furnizor (QR omis)
- `POST /api/v1/voice-task` — `.ogg/.mp4/.m4a` → faster-whisper (RO) → Gemini → `Task`
- `POST /api/v1/vision-task` — screenshot → Gemini Vision → `Task` (pt. Shortcut iOS Back Tap dedicat task-urilor)
- `POST /api/v1/smart-screenshot` — endpoint UNIC pt. Shortcut iOS: acceptă orice câmp form-data (nu doar `"file"`, Shortcuts trimite uneori fără nume), răspunde INSTANT, procesarea (clasificare + extragere) rulează în `BackgroundTasks` (`_proceseaza_smart_screenshot_bg`) fiindcă Shortcuts are timeout mai mic decât durata Gemini; rezultatul + orice eroare ajunge în `DebugRequestLog`
- `GET /api/v1/invoices` — listă completă, sortată desc după `creat_la`, sursă de polling live (2s) GUI
- `GET /api/v1/invoices/{invoice_id}/reminder-link` — Recuperare Creanțe 1-Tap: generează link `wa.me/...?text=...` precompletat (NU trimite nimic automat — Twilio Sandbox nu poate trimite programatic către numere ce nu s-au alăturat sandboxului, deci userul dă Send manual)
- `PATCH /api/v1/invoices/{invoice_id}/deductibility` — body `{pct: 50|100}`, validează exact aceste 2 valori
- `GET /api/v1/debug/logs?limit=50` — jurnal ingestie (nu e scopat pe tenant — diagnostic, nu date business)
- `GET /api/v1/tasks` — sortat asc după `data_limita`
- `PATCH /api/v1/tasks/{task_id}/toggle` — comută ACTIV/FINALIZAT
- `POST /api/v1/create-invoice` — Invoice Factory manuală, generează numărul intern `FE-{an}-{secvență:04d}`
- `PATCH /api/v1/settings/sold-curent` — input pt. `calculeaza_runway`
- `PATCH /api/v1/settings/email-contabila`
- `POST /api/v1/export/email` — trimite (Resend) HTML cu toate facturile lunii curente către email contabilă (parametru sau cel salvat)
- `GET /api/v1/export/saga` — descarcă XML (`Content-Disposition: attachment`) — vezi disclaimer SAGA în `05-...md`
- `GET /api/v1/fiscal/simulate?suma_achizitie_ron=` — simulator optimizare fiscală (impozit dividende)
- `GET /api/v1/expenses/by-category` — agregare 30 zile pt. widget dashboard

## Management Firme (ANAF + „Stalker Fiscal”)
- `POST /api/v1/companies/onboard` — body `{cui}`, upsert `MonitoredCompany` tip `PROFIL_PROPRIU`
- `GET /api/v1/companies` — profil propriu + competitori, sortat desc
- `GET /api/v1/companies/search?q=` — căutare mock (nu are sursă reală încă)
- `POST /api/v1/companies/stalk` — body `{cui}`, salvează profil + 8 ani financiare (mock) ca `COMPETITOR`
- `GET /api/v1/companies/{company_id}/financials` — cache local (`date_financiare_json`) altfel refetch ANAF
- `GET /api/v1/companies/treasury-iban?q=&treasury=` — generator IBAN trezorerie (mock)

## AI Copilot + Calendar fiscal
- `POST /api/v1/chat` — body `{intrebare}`; dacă Gemini declanșează tool call `create_invoice`, execută efectiv emiterea și confirmă textual
- `GET /api/v1/calendar/analytics` — tot pachetul `CalendarAnalytics` (evenimente + impozit Q2 + bilanț dividende + prag TVA + runway)

## Webhook Twilio (WhatsApp Sandbox — canalul REAL)
- `POST /api/v1/twilio-webhook` — form fields `From, Body, NumMedia, MediaUrl0, MediaContentType0`. Rutare: media prezent → `_proceseaza_media_twilio` (PDF/imagine → factură; audio → transcriere → task); altfel `Body` prezent → `_proceseaza_text_twilio` (vezi mai jos); altfel mesaj „nu am primit conținut”. **Întotdeauna** trimite o confirmare WhatsApp reală (Twilio API) înainte de a răspunde la webhook, și **întotdeauna** loghează în `DebugRequestLog`, indiferent de succes/eșec. Răspunsul HTTP e TwiML gol (confirmarea reală s-a trimis deja separat, direct prin API).
  - `_proceseaza_text_twilio` — cascadă de reguli, în ordine: (1) text exact `"50"`/`"100"` → rezolvă deductibilitate pendinte pe ultima factură combustibil în așteptare; (2) conține cuvinte cheie cash (`_CUVINTE_CASA`) → extrage comandă de casă cu Gemini; (3) fallback implicit → orice altceva devine `Task` prin Gemini.
- `_verifica_duplicat` / `DuplicateInvoiceError` / `_creeaza_si_inregistreaza_factura` — funcțiile comune folosite de TOATE căile de ingestie (upload manual, Twilio, WhatsApp Meta) — vezi Anti-Duplicate Shield în `02-BACKEND.md`. Notă cod: verificarea de aplicație rulează ÎNAINTE de insert, dar există și un catch de rezervă pe `IntegrityError` (constraint DB) în caz de race condition.

## Webhook WhatsApp (Meta Cloud API — MOCK, canal secundar neactiv în producție)
- `GET /webhook/whatsapp` — challenge-response de verificare Meta (`hub.mode/hub.verify_token/hub.challenge`)
- `POST /webhook/whatsapp` — rutare pe `message["type"]` (`document`→factură, `text`→`raspunde_intrebare_financiara` text-to-SQL). Rezolvă tenant-ul din `TenantSettings.whatsapp_phone_number` (multi-tenant real aici, spre deosebire de restul MVP-ului care e single-tenant implicit) — dacă numărul nu e asociat niciunui tenant, trimite mesaj de eroare și oprește.

## Open Banking (Salt Edge) — vezi `03-SALTEDGE.md` pt. toate detaliile/bug-urile
`POST /api/v1/bank/connect`, `GET /api/v1/bank/connections`, `POST /api/v1/bank/connections/{id}/sync`, `GET /api/v1/bank/accounts`, `GET /api/v1/bank/transactions`, `POST /api/v1/payments/initiate`, `GET /api/v1/payments`, `POST /api/v1/payments/{id}/refresh-status`, `POST /webhook/saltedge`.

## Panou `/dev-admin` (CRUD brut, fără protecție separată — single-tenant local)
- `PATCH /api/v1/admin/invoices/{id}` — editare parțială orice câmp (`suma_totala, status_plata, numar_factura, nume_furnizor, data_scadenta`)
- `DELETE /api/v1/admin/invoices/{id}` — șterge, cu grijă la FK: șterge întâi `Payment` asociat (commit separat) apoi `Invoice`
- `POST /api/v1/admin/invoices` — creare directă fără AI (pregătire scenarii demo)
- `GET /api/v1/admin/mock-settings` / `PATCH /api/v1/admin/mock-settings` — citește/schimbă flagurile mock **in-memory** (nu persistă la restart — pt. asta editează `.env`); acoperă `oblio, whatsapp, resend, anaf, stripe, saltedge` + citește (nu scrie) `ai_provider`
- `GET /api/v1/admin/logs?limit=50` — Log Viewer din `log_buffer_handler`
- `GET /api/v1/admin/saga-preview` — preview XML fără trimitere efectivă

## Auth (JWT, strat aditiv — vezi `01-ARHITECTURA.md`)
- `POST /api/v1/auth/register` — body `{email, parola, cui, telefon_whatsapp?}`. Auto-completează `nume_firma` de la ANAF (fallback la `"Firmă CUI {cui}"` dacă ANAF eșuează, nu blochează înregistrarea). Verifică unicitate atât pe email cât și pe CUI (409 dacă oricare există deja). Creează `Tenant` + `TenantSettings` gol + `User`, emite JWT.
- `POST /api/v1/auth/login` — body `{email, parola}`. 401 generic („email sau parolă incorectă”) dacă oricare verificare eșuează — nu dezvăluie care anume.

## Billing SaaS (Stripe — pt. abonamentul PROPRIU Plăți AI, nu al clienților)
- `POST /api/v1/billing/checkout` — body `{email_client}` → Stripe Checkout mode=subscription
- `GET /api/v1/billing/invoice` — query params (`numar_factura, nume_client, email_client, suma_ron, luna_facturata`) → HTML gata de print/PDF, cu QR propriu

## Registru de Casă
- `GET /api/v1/cash-ledger/balance` — `{sold_casa_ron}`
- `GET /api/v1/cash-ledger` — listă mișcări, desc
- `POST /api/v1/cash-ledger` — body `{suma_ron, tip, descriere?}` — echivalentul GUI al comenzii vocale/text WhatsApp

---

## Funcții helper interne cheie (nu sunt rute, dar sunt punctul de convergență a mai multor rute)
- `_tenant_implicit(session)` — primul (singurul) `Tenant`+`TenantSettings` din DB; 404 cu mesaj explicit „rulează seed_tenant.py” dacă lipsește
- `_obtine_tenant(session, tenant_id)` — variantă cu id explicit, pt. rutele `/tenants/{id}/...`
- `_creeaza_si_inregistreaza_factura(...)` — punctul comun pt. TOATE căile de ingestie de facturi PRIMITE (verifică duplicat → salvează → aplică regula deductibilitate combustibil → înregistrează Oblio)
- `_creeaza_factura_emisa(...)` — punctul comun pt. facturi EMISE (formular manual SAU tool call Gemini), generează numărul intern și QR
- `_rezolva_tenant_dupa_numar(...)` — folosit DOAR de webhook-ul Meta (multi-tenant real pe număr WhatsApp)
- `_verifica_duplicat` / `DuplicateInvoiceError` — Anti-Duplicate Shield, aplicat înainte de orice insert de factură PRIMITĂ
