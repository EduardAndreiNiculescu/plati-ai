# Referință exhaustivă — modele DB + fiecare serviciu, câmp cu câmp / funcție cu funcție

Acest fișier e completarea detaliată a `02-BACKEND.md` (care rămâne rezumatul de nivel înalt).
Scopul aici: nimic nu trebuie redescoperit citind codul de la zero — orice câmp, orice funcție,
orice decizie non-evidentă e documentată explicit.

---

## 1. `models.py` — toate tabelele, câmp cu câmp

### `Tenant` (`tenants`)
`id, nume_firma, cui (unique, index), creat_la`. Relații: `settings` (1-la-1 cu `TenantSettings`), `invoices` (1-la-N).

### `TenantSettings` (`tenant_settings`)
- `tenant_id` (FK unic — un singur settings per tenant)
- `encrypted_oblio_email`, `encrypted_oblio_api_key` — criptate AES-256-GCM (`services/crypto.py`), niciodată plaintext în DB
- `vector_fiscal`: enum `MICRO` | `PROFIT`
- `whatsapp_phone_number` — cheie de rutare multi-tenant a mesajelor primite (indexat)
- `incasari_t2_ron` (implicit **265 000** — deliberat aproape de plafonul TVA de 300 000 ca demo-ul să arate avertizarea activă)
- `iban_incasare` — IBAN-ul PROPRIU al firmei (beneficiar QR pe facturile EMISE), diferit de `Invoice.iban_furnizor`
- `sold_curent_ron` (implicit 15 000) — punct de plecare pt. `calculeaza_runway()`
- `email_contabila` — destinație export SAGA/email

### `Invoice` (`invoices`) — tabela centrală
`UniqueConstraint(tenant_id, cui_furnizor, numar_factura)` — **Anti-Duplicate Shield** (nume constraint: `uq_invoice_furnizor_serie`).

Câmpuri:
- `tip_factura`: `PRIMITA` (cheltuială, de la furnizor) | `EMISA` (venit, către client) — index
- `nume_furnizor/cui_furnizor/iban_furnizor` — la EMISĂ conțin datele FIRMEI NOASTRE (beneficiar QR), nu ale furnizorului
- `nume_client`, `descriere`, `telefon_client` — doar relevante la EMISĂ; `telefon_client` alimentează link-ul wa.me al butonului de recuperare creanțe 1-Tap
- `categorie_cheltuiala` — enum text liber dedus de Gemini (`schemas.CategorieCheltuiala`), doar la PRIMITĂ
- `este_bon: bool` — bon fiscal vs. factură propriu-zisă (regim de deductibilitate diferit)
- `deductibility_pct: Optional[int]` — `None` = „în așteptare” (implicit doar pt. `categorie_cheltuiala == "combustibil"`), altfel `50` sau `100`
- `status_saga: bool` — bifat după includerea într-un export SAGA, evită dubla exportare
- `suma_totala, tva, moneda, data_emitere, data_scadenta`
- `status_plata`: `NEPLATIT` | `IN_ASTEPTARE_APROBARE_BT` | `PLATIT`
- `oblio_document_id` — id-ul întors de Oblio (mock sau real)
- `sursa_whatsapp_message_id` — trasabilitate
- `qr_code_base64` — PNG data-URI EPC069-12, generat o singură dată la extragere

### `Task` (`tasks`)
`titlu_task, context_detaliat, data_limita, ora_limita, prioritate (URGENT/MEDIU/SCAZUT), status_task (ACTIV/FINALIZAT), sursa` (voce/screenshot/manual).

### `DebugRequestLog` (`debug_request_logs`)
Jurnal brut per request de ingestie, indiferent de canal (`sursa`: `twilio_whatsapp` | `iphone_shortcut`). Câmpuri notabile: `num_media, media_url, media_content_type, tip_detectat` (`factura_pdf|factura_imagine|voce|text|irelevant|necunoscut`), `text_transcris` (doar voce), `succes, mesaj_confirmare, eroare, durata_ms`. Sursă exclusivă pentru pagina „Debug” din GUI.

### `MonitoredCompany` (`monitored_companies`)
Firme onboardate (`tip=PROFIL_PROPRIU`) sau urmărite ca „Stalker Fiscal” (`tip=COMPETITOR`). `date_financiare_json` = cache serializat al `list[FinancialYear]` (evită re-apelare ANAF la fiecare randare).

### `CashLedger` (`cash_ledger`)
`tip (INCASARE/PLATA), suma_ron, descriere, sursa`. **Fără câmp de sold** — soldul e mereu derivat live (`services/cash_ledger.py`).

### `User` (`users`)
`email (unique), parola_hash (bcrypt), telefon_whatsapp (unique)`. Strat ADITIV — vezi `01-ARHITECTURA.md`.

### Open Banking — `BankConnection` / `BankAccount` / `BankTransaction` / `Payment`
Vezi `03-SALTEDGE.md` pentru fluxul complet; aici doar schema:
- `BankConnection`: `saltedge_customer_id, saltedge_connection_id (Optional — populat abia din callback), nume_provider, status (IN_ASTEPTARE/ACTIVA/EROARE/REVOCATA), ultima_sincronizare`
- `BankAccount`: `bank_connection_id (FK), saltedge_account_id (unique), nume, iban, sold_curent, moneda`
- `BankTransaction`: `UniqueConstraint(saltedge_transaction_id)`, `matched_invoice_id` (FK opțional spre `invoices` — teren pregătit pentru reconciliere automată viitoare, **serviciul `services/reconciliere.py` menționat în comentariu NU există încă**, e doar intenție documentată în cod)
- `Payment`: `invoice_id` FK **unique** (o singură plată activă per factură), `saltedge_payment_id, status (IN_ASTEPTARE/PROCESARE/EXECUTATA/ESUATA), suma, moneda, iban_creditor, nume_creditor, eroare`.
  **Cusur minor de cod cunoscut**: `creat_la` e declarat de două ori (linia finală și una mai sus) — Python păstrează doar ultima definiție, nu produce bug funcțional, dar dacă editezi acest model curăță duplicat.

---

## 2. `database.py`
Engine async (`asyncpg`) + `async_session_factory` cu **`expire_on_commit=False`** — fără asta, accesarea unui atribut după `commit()` ar declanșa un refresh lazy sincron care crapă în context async (`MissingGreenlet`). `init_db()` rulează `SQLModel.metadata.create_all()` — creează DOAR tabelele ale căror clase model au fost deja IMPORTATE în procesul curent (metadata se populează la import, nu la definire pe disc).

## 3. `config.py` — toate setările, grupate
Citește `.env` via `pydantic-settings`. Grupuri: aplicație, DB, criptare (`encryption_key_b64`, 32 bytes base64), Gemini + provider AI (`ai_provider`, comută `gemini`/`ollama`), Oblio, WhatsApp Meta (mock), Twilio (real), ngrok, Resend (mock), ANAF (`anaf_mock` — dar `obtine_firma()` ignoră acest flag, e mereu real), Stripe (mock), JWT, **Salt Edge** (vezi `03-SALTEDGE.md`), cron, Whisper (`whisper_model_size="large-v3"`, detecție CUDA automată).

## 4. `schemas.py` — toate schemele Pydantic (structured output Gemini + validare)
- `CategorieCheltuiala` (enum): combustibil, protocol, birotica, utilitati, marketing, software_abonamente, transport_cazare, altele
- `InvoiceExtractionSchema` — schema STRICTĂ trimisă ca `response_schema` la Gemini pt. extragere factură (toate câmpurile din `Invoice` relevante + `categorie_cheltuiala`)
- `PrioritateTaskLLM`, `ExtractedTask` — extragere task din voce/imagine, cu `titlu_task, context_detaliat, data_limita, ora_limita, prioritate`
- `TipContinutScreenshot` (`factura|task|irelevant`), `ScreenshotClassification` — clasificare automată pt. endpoint-ul unic din Shortcut-ul iOS (`/api/v1/smart-screenshot`)
- `CreateInvoiceRequest` — payload emitere factură (folosit atât de formularul manual, cât și de tool call-ul Gemini `create_invoice`)
- `TipMiscareCasaLLM`, `ComandaCasa` — extragere mișcare Registru de Casă din voce/text
- `WhatsAppOutboundMessage` — payload simplu `to/body`

---

## 5. Servicii — fiecare fișier, funcție cu funcție

### `services/ai.py` — orchestrator Gemini (singurul punct de intrare folosit de `main.py`)
Toate funcțiile publice sunt DISPATCHERE: verifică `settings.ai_provider` și rutează fie spre implementarea `_..._gemini()` din acest fișier, fie spre `services/ollama_client.py` (echivalent local, aceleași semnături). `main.py` nu știe niciodată care provider e activ.

- `extraie_factura(file_bytes, mime_type)` → `InvoiceExtractionSchema`. Trimite fișierul (PDF **sau** imagine — Gemini acceptă ambele nativ) + prompt „nu inventa valori dacă lipsesc”.
- `raspunde_intrebare_financiara(session, tenant_id, intrebare)` → **text-to-SQL**: Gemini generează un `SELECT` (system prompt descrie schema `invoices`), validat să (a) înceapă cu `select`, (b) nu conțină cuvinte din `_CUVINTE_INTERZISE` (insert/update/delete/drop/alter/truncate/`;--`/grant/revoke), apoi rulat cu `tenant_id` legat ca parametru — niciodată interpolat direct în string. Al doilea apel Gemini formatează rezultatul ca mesaj WhatsApp în română.
- `extrage_task_din_text(text_transcris)`, `extrage_task_din_imagine(...)` → `ExtractedTask`, ambele folosesc `_data_referinta_ro()` (data curentă formatată în română) ca ancoră explicită în prompt, altfel Gemini calculează date relative („luni”, „peste 3 zile”) greșit față de cunoștințele lui interne despre dată.
- `extrage_comanda_casa(text)` → `ComandaCasa` — dacă textul nu descrie clar o mișcare cash, Gemini poate genera valori incoerente; validarea strictă a schemei prinde asta, apelantul tratează excepția ca „nu e o comandă de casă”.
- `clasifica_screenshot(image_bytes, mime_type)` → `ScreenshotClassification` — folosit de endpoint-ul unic din Shortcut-ul iOS, care NU cere userului să aleagă tipul de conținut.
- `chat_financiar_copilot(session, tenant_id, intrebare)` → `tuple[str | None, dict | None]` — **tool calling**: construiește context text din TOATE facturile+task-urile tenant-ului (marcând explicit EMISĂ vs. PRIMITĂ ca Gemini să nu le confunde), apelează Gemini cu `_CREATE_INVOICE_TOOL` disponibil. Dacă Gemini decide să cheme tool-ul `create_invoice`, întoarce `(None, {"name":..., "args":...})`; altfel `(text, None)` — exact unul din cele două e non-None. `main.py` execută efectiv crearea facturii când primește un tool_call.

### `services/ollama_client.py` — echivalent 100% local (fallback, NEACTIV — `ai_provider="gemini"`)
Vision: `qwen2.5vl:7b`. Text/tool-calling: `qwen2.5:7b-instruct`. PDF-urile sunt rasterizate manual la 200 DPI cu `pypdfium2` înainte de a fi trimise modelului vision (spre deosebire de Gemini, care acceptă PDF direct). **Respins explicit de user** după ce a inventat o sumă greșită la testare (2808 în loc de 2017) — păstrat în cod ca opțiune viitoare, nu-l reactiva fără cerere explicită.

### `services/anaf_client.py`
- `obtine_firma(cui)` → **mereu real**, bate webservice-ul OFICIAL ANAF (`webservicesp.anaf.ro/api/PlatitorTvaRest/v9/tva`, gratuit, fără auth, rate limit 1 req/s). Payload: `[{"cui": int, "data": azi}]`. Parsează `date_generale` + `inregistrare_scop_Tva.scpTVA`. Ridică `ValueError` dacă `found` e gol (CUI radiat/invalid).
- `obtine_financiare(cui)`, `cauta_firme(query)`, `cauta_iban_trezorerie(...)` → toate încă pe **Mock Engine** (`settings.anaf_mock`), determinist seed-uite pe input. Sursa reală intenționată era `demoanaf.ro`, blocată de Cloudflare — **niciun bypass construit deliberat**, decizie explicită a userului.

### `services/fiscal.py` — reguli fiscale România 2026
Constante cheie: `PRAG_TVA_LEGAL_RON=300_000`, prag avertizare 85%, `COTA_IMPOZIT_MICRO_PROCENT=1.0` (presupune firmă cu ≥1 angajat — altfel legal ar fi 3%, ajustează manual dacă vectorul fiscal diferă), `COTA_IMPOZIT_DIVIDENDE_PROCENT=8.0`, fereastra T2 2026 = `1 apr – 30 iun`.
- `calculeaza_runway(session, tenant_settings)` → proiectează zi cu zi soldul pe 90 de zile (`ORIZONT_RUNWAY_ZILE`) combinând: facturi PRIMITE neplătite scadente (ieșiri), facturi EMISE neplătite scadente (intrări), evenimente fiscale fixe (`_evenimente_fixe()`: salarii 10 ale lunii, D112+D300+impozit trimestrial 25 iulie critic, etc.). Găsește prima zi în care soldul proiectat ar deveni negativ → mesaj „Șefu, pe data de X rămâi pe zero lei — ai nevoie de Y RON”.
- `calculeaza_analytics(session, tenant_settings)` → agregă tot într-un singur `CalendarAnalytics`: evenimente fiscale, impozit trimestrial Q2, bilanț dividende T2 (profit brut T2 − impozit 8%), prag TVA (status ok/avertizare/depasit), runway.
- `calculeaza_cheltuieli_pe_categorie(session, tenant_id)` → agregă facturile PRIMITE din ultimele 30 zile pe `categorie_cheltuiala`, sortat descrescător — widget dashboard.
- `simuleaza_optimizare_fiscala(session, tenant_settings, suma_achizitie_ron)` → simulează impactul unei achiziții deductibile ipotetice DOAR asupra impozitului pe dividende (8%, calculat pe profit) — **explicit NU afectează** impozitul pe venitul micro (1%/3%, calculat pe încasări brute, nu pe profit). Distincție importantă de nu confundat quando extinzi feature-ul.

### `services/saga_export.py`
`genereaza_xml_export(invoices, luna)` → XML generic (nu SAGA-specific confirmat) cu câmpuri uzuale contabilitate românească. **Avertisment explicit în cod**: SAGA nu are o schemă publică unică — înainte de folosire reală, cere unei contabile un export-test din SAGA ei ca să confirmi formatul exact așteptat.

### `services/qr.py`
`construieste_epc_string(...)` → payload text EPC069-12 (11 rânduri, format „BCD/002/1/SCT/[BIC gol]/nume/IBAN/monedă+sumă/[purpose gol]/[referință goală]/mesaj”). `genereaza_qr_base64(...)` → randează cu `qrcode` lib, întoarce PNG ca data-URI base64. **Notă**: standardul oficial EPC cere strict EUR; aici se forțează RON conform cerinței produsului — majoritatea băncilor românești (inclusiv BT) citesc formatul oricum, dar un scanner EPC strict-conform ar putea refuza câmpul de sumă.

### `services/crypto.py`
AES-256-GCM (`cryptography` lib). `_get_key()` decodează `ENCRYPTION_KEY_B64`, ridică `ValueError` dacă nu are exact 32 bytes. `encrypt(plaintext)` → base64(nonce 12B + ciphertext). `decrypt(token)` → invers. Folosit exclusiv pentru cheile Oblio per-tenant stocate în `TenantSettings`.

### `services/resend_client.py`
`trimite_export_facturi(catre, subiect, html)` — Mock Engine standard (`settings.resend_mock`). Mock: loghează + `id` fals. Real: `POST api.resend.com/emails` cu Bearer token.

### `services/whatsapp.py` (Meta Cloud API — MOCK, nefolosit în producție)
`send_text(to, body)`, `download_media(media_id)` (mock citește un PDF local fix din `settings.sample_invoice_path`, ridică `FileNotFoundError` cu mesaj explicit dacă lipsește), `get_media_url(media_id)`. Canalul REAL de WhatsApp folosit efectiv e Twilio (`services/twilio_client.py`), nu acesta.

### `services/twilio_client.py` (Twilio WhatsApp Sandbox — **REAL**, canalul activ)
`_normalizeaza_whatsapp(numar)` — asigură prefixul `whatsapp:` cerut de Twilio. `trimite_whatsapp_twilio(catre, mesaj)` — Basic Auth cu `account_sid`/`auth_token`. `descarca_media_twilio(media_url)` — URL-urile media Twilio cer aceeași autentificare Basic Auth (nu sunt publice), `follow_redirects=True` necesar.

### `services/whisper_service.py`
`load_whisper_model()` — detectează CUDA (`ctranslate2.get_cuda_device_count()`), dar **nu se oprește la atât**: rulează `_valideaza_inferenta()` (1 secundă de audio silențios) fiindcă un GPU detectat nu garantează că cuBLAS/cuDNN sunt de fapt utilizabile — dacă inferența reală eșuează, face fallback pe CPU/float32 în loc să crape la primul request al userului. Pe Windows, `_adauga_directoare_cuda_dll()` face prepend manual în `PATH` a directoarelor DLL din pachetele pip `nvidia-cublas-cu12`/`nvidia-cudnn-cu12` — `os.add_dll_directory()` singur NU e suficient pentru `ctranslate2` pe Windows. `transcribe_audio(...)` e blocantă — apelată din `main.py` via `asyncio.to_thread`.

### `services/log_buffer.py`
`InMemoryLogHandler` — `logging.Handler` custom, `deque(maxlen=200)` în RAM (nimic pe disc). Sursa panoului Log Viewer din `/dev-admin`. Se pierde complet la restart.

### `tasks/cron.py`
- `verifica_runway_risc()` — rulează `calculeaza_runway()` pt. fiecare tenant; dacă status devine `"risc"`, trimite mesajul de alertă pe WhatsApp **o singură dată pe zi** per tenant (deduplicare în memorie via `_ultima_alerta_runway: dict[tenant_id, date]` — **se resetează la restart server**, nu persistă în DB).
- `verifica_facturi_scadente()` — alertă WhatsApp pentru facturi PRIMITE neplătite cu scadență ≤ `settings.scadenta_alerta_ore` (implicit 48h).

### `scheduler.py`
`AsyncIOScheduler` (APScheduler) — ambele job-uri de mai sus rulează la interval `settings.cron_interval_minute` (implicit 60 min). Comentariu explicit în cod: pentru scalare mai mare (multi-worker, retry avansat), înlocuiește cu Celery+Redis păstrând aceleași funcții din `tasks/`.

### `services/oblio.py`
`inregistreaza_cheltuiala(invoice_data)` — Mock Engine (`settings.oblio_mock`). Real: `_authenticate()` obține Bearer token (`client_id`=email, `client_secret`=api_key), apoi `POST /docs/expense`. **TODO explicit în cod**: payload-ul real nu e încă validat contra documentației Oblio API v2 — punct de plecare rezonabil, nu confirmat.

### `services/stripe_client.py`
- `genereaza_link_plata(...)` — Mock Engine, TODO explicit pt. `stripe.PaymentLink.create` real.
- `creeaza_checkout_session(email_client)` — Stripe Checkout mode=subscription pt. abonamentul SaaS LUNAR AL NOSTRU (Plăți AI → clienții noștri), nu billing-ul clienților lor.
- `genereaza_factura_saas_html(...)` — generator HTML de factură proprie (Plăți AI SRL → client), cu QR EPC069-12 propriu (`_IBAN_INCASARE_PLATI_AI` — **placeholder, TODO**: IBAN real când firma e înființată legal).

### `services/auth.py`
`hash_parola`/`verifica_parola` (bcrypt), `creeaza_token(user_id, tenant_id)` (JWT HS256, expiră în `settings.jwt_expirare_ore`, implicit 7 zile), `decodeaza_token(token)` (ridică `jwt.ExpiredSignatureError`/`InvalidTokenError`, prinse în `main.py` → 401). **Repetat pentru claritate**: acest strat există și funcționează integral, dar nu e impus pe rutele vechi — vezi `01-ARHITECTURA.md`.

### `services/cash_ledger.py`
`calculeaza_sold_casa(session, tenant_id)` — SUM încasări − SUM plăți, mereu recalculat, niciodată cache-uit. `proceseaza_comanda_casa(...)` — inserează mișcarea, întoarce `RezultatComandaCasa` cu mesaj de confirmare gata de trimis pe WhatsApp.

### `services/saltedge_client.py`
Documentat exhaustiv, separat, în `03-SALTEDGE.md` — nu duplicat aici.

---

## 6. `scripts/` — utilitare one-off (rulate manual, nu la fiecare pornire)
- `scripts/seed_tenant.py` — creează UN singur `Tenant` de test + `TenantSettings` cu `whatsapp_phone_number="40712345678"` (trebuie să corespundă cu `NUMAR_TEST` din `test_webhook.py`). Rulează o singură dată pe o DB goală.
- `scripts/seed_demo_data.py` — **idempotent** (șterge facturile tenant-ului înainte de reinserare): 20 facturi realiste iulie–august 2026 pentru un SRL românesc (Dedeman, Digi, eMAG, Vodafone, Orange, Enel, ANAF D112/D300/impozit micro, salarii, Fan Courier, Metro, agenție marketing, imobiliare, contabilitate, asigurări). Setează și `incasari_t2_ron=265_000` dacă diferă. Rulare: `python -m scripts.seed_demo_data`.
- `scripts/test_webhook.py` — simulează payload-uri Meta WhatsApp (NU Twilio) către `/webhook/whatsapp`, două moduri: `document` (factură PDF mock) sau `text` (întrebare chat AI). Util doar pt. testarea rapidă a rutei mock, nu a fluxului Twilio real.

---

## 7. Observații pentru un dev nou care preia proiectul
- Tot ce e „mock” are exact același nume de funcție ca varianta „real” cu prefix `_mock_`/`_real_` — schimbarea unui flag în `.env` (sau din `/dev-admin`) e singura acțiune necesară, nu trebuie umblat în cod pt. asta.
- Fiecare integrare externă are propriul client class (`XClient`) cu `self.mock` citit din `settings` la instanțiere — dacă schimbi flagul la runtime (din `/dev-admin`), clienții deja instanțiați NU se actualizează automat (fiecare request din `main.py` instanțiază un client nou, deci practic funcționează, dar reține asta dacă vreodată se cache-uiește o instanță global).
- `main.py` e singurul loc cu rute — nu există routere FastAPI separate (`APIRouter`), tot e definit direct pe `app`. La proiect mai mare, prima refactorizare utilă ar fi separarea pe module de rute.
