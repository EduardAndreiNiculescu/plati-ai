# Open Banking (Salt Edge) — deep dive

Integrare AIS (conturi/tranzacții) + PIS (plăți automate) cu Salt Edge, folosind **Banca Transilvania (Sandbox)** ca provider real de test — nu o bancă fake generică.

## Fișiere
- `services/saltedge_client.py` — client complet, Mock Engine + apeluri reale
- `main.py` — endpoint-uri: `POST /api/v1/bank/connect`, `GET /api/v1/bank/connections`, `POST /api/v1/bank/connections/{id}/sync`, `GET /api/v1/bank/accounts`, `GET /api/v1/bank/transactions`, `POST /api/v1/payments/initiate`, `GET /api/v1/payments`, `POST /api/v1/payments/{id}/refresh-status`, `POST /webhook/saltedge`
- Frontend: `src/features/open-banking/` (pagină dedicată) + buton „Plătește automat" în tabelul de Facturi (`invoice-pay-button.tsx`)
- **Documentație API salvată integral** (procurată direct de la Salt Edge, nu inventată): `saltedge-api-education.md`, `saltedge-data-enrichment-api.md`, `saltedge-payments-api-reference.md`, `saltedge-api-reference-full.md` — toate în root-ul proiectului (`AI antreprenori/`, nu în `plati-ai/`). **Citește-le înainte să modifici ceva aici** — API Reference-ul complet e în `saltedge-api-reference-full.md`.

## Credențiale (`.env`)
```
SALTEDGE_MOCK=False          # ATENȚIE: e pe False = apeluri REALE către saltedge.com
SALTEDGE_APP_ID=...
SALTEDGE_SECRET=...
SALTEDGE_DEFAULT_CUSTOMER_ID=<customer-id-din-dashboard>   # Customer creat manual în Dashboard
SALTEDGE_PROVIDER_CODE_AIS=bt_trans_oauth_client_ro_xf
SALTEDGE_PROVIDER_CODE_PIS=bt_trans_oauth_client_ro_xf
FRONTEND_BASE_URL=http://localhost:5173   # pt. return_to (redirect browser, NU callback)
NGROK_BASE_URL=https://your-subdomain.ngrok-free.dev   # tunel spre backend:8000, pt. callback-uri server-to-server
```
**Aplicația Salt Edge e în status "Pending"** (nu Test, nu Live) — suficient pt. testare cu provideri Sandbox/Fake, dar cu limite (10 conexiuni fake max — Sandboxe reale ca BT nu par afectate de limita asta).

## Dashboard Salt Edge — configurare necesară (deja făcută)
Settings → Callbacks, ambele tab-uri (Account Information ȘI Payment Initiation) trebuie să pună URL-ul ngrok + `/webhook/saltedge` la TOATE câmpurile (Success/Fail/Notify/Destroy/Provider changes/Consent changes) — un singur endpoint le gestionează pe toate, ramifică pe conținutul payload-ului.

## Bug-uri reale găsite și reparate (istoricul complet, ca să nu le repeți)
Toate confirmate din API Reference-ul real, nu ghicite:

1. **URL Payments greșit**: `/payments` → **`/payments/create`**
2. **Payload Payments plat → imbricat**: `provider: {code, include_sandboxes}`, `template_identifier` (nu `template`), `payment_attributes: {...}` (nu `fields`), `attempt: {return_to, locale}` (nu flat)
3. **`customer_ip_address` obligatoriu** la Payments, lipsea
4. **Vocabular de statusuri Payments real**: `initiated, initiated_info_required, authorizing, authorized, settled, executed, failed` — NU `success`/`in_progress`. Status final = `settled` SAU `executed`. Centralizat în `MAPARE_STATUS_PLATA` (`saltedge_client.py`), importat oriunde e nevoie — nu duplica dicționarul.
5. **Connect (AIS) payload plat → imbricat**: la fel, `provider: {code, ...}` nu `provider_code`
6. **Scopes de consimțământ greșite**: valorile reale sunt `holder_info, accounts, balance, transactions` — nu inventate
7. **`connection_id` NU vine în răspunsul inițial la Connect** — doar `connect_url`. ID-ul conexiunii se află abia din callback-ul Success. Fix: `main.py:webhook_saltedge()` are fallback — dacă nu găsește conexiunea după `saltedge_connection_id`, ia „cea mai recentă conexiune în așteptare fără ID" și i-l atribuie.
8. **IBAN-uri fără checksum valid** — datele demo au IBAN-uri inventate (`...XX` la final), Salt Edge le validează strict (MOD-97). Generator valid: vezi funcția din istoricul de conversație sau orice librărie IBAN standard.
9. **SEPA suportă STRICT EUR** (numele literal: Single **E**uro Payments Area) — pt. RON trebuie template **`DOMESTIC`**. Cod: `template_identifier = "SEPA" if moneda.upper() == "EUR" else "DOMESTIC"`.
10. **`return_to` trebuia să indice spre frontend** (`localhost:5173`), nu spre backend prin ngrok — `return_to` e o redirecționare de BROWSER (userul propriu), nu un callback server-to-server. De-asta există `FRONTEND_BASE_URL` separat de `NGROK_BASE_URL`.
11. **`PUT /payments/{id}/refresh` respinge plățile deja finalizate** (`PaymentCannotBeRefreshed`) — funcționează doar cât timp plata e încă în curs. Pt. citire universală (mereu funcțională), folosește **`GET /payments/{id}`** (Show), nu PUT refresh. `status_plata()` din `saltedge_client.py` face asta corect acum.

## Verificare semnătură callback — NEIMPLEMENTATĂ COMPLET (gap cunoscut)
`SaltEdgeClient.verifica_semnatura_callback()` e **fail-closed** în afara mock-ului — respinge orice callback real, pentru că nu avem încă cheia publică Salt Edge (cea cu care EI semnează, nu a noastră) implementată. Efect practic: webhook-urile automate de la Salt Edge NU actualizează statusul plăților automat acum — trebuie apelat manual `POST /api/v1/payments/{id}/refresh-status` (GUI are buton pt. asta) după ce userul termină Widget-ul. **Următorul pas real de făcut** înainte de a te baza pe automatizare completă fără intervenție manuală.

## Test reușit (confirmat, 2026-07-07)
Plată reală de 6800 RON către un furnizor, prin Widget Salt Edge + Banca Transilvania Sandbox → status final `executed`/`settled` → factura marcată automat `platit` local. Fluxul complet funcționează.

## SaltEdgeApiError — gestionare erori
`services/saltedge_client.py:SaltEdgeApiError` — orice răspuns non-2xx de la Salt Edge e logat COMPLET (class, message, request body original) și ridică această excepție, prinsă în `main.py` și tradusă în `HTTPException(422, detail=f"{error_class}: {message}")`. Nu înghiți erorile Salt Edge silențios — mesajul lor exact e valoros pt. debugging (a permis identificarea rapidă a bug-urilor #8 și #9 de mai sus).
