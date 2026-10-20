# Frontend + Setup local

## Frontend — structură (`GUI/shadcn-admin-main/`)
Bazat pe template shadcn-admin, rebranded. Routing file-based TanStack Router în `src/routes/` — `routeTree.gen.ts` se regenerează AUTOMAT de plugin-ul Vite când pornești `npm run dev` sau `vite build` (dacă adaugi o rută nouă și `tsc -b` zice "not assignable to FileRoutesByPath", pornește dev serverul o dată, se regenerează singur).

Structură pe feature (`src/features/<nume>/`):
- `index.tsx` — pagina principală
- `components/` — componente specifice feature-ului
- `data/use-<nume>.ts` — hook-uri TanStack Query (polling live 2-4s pe majoritatea, `apiClient` din `src/lib/api-client.ts`)

Feature-uri existente: `dashboard`, `invoices`, `tasks` (rută `/task-uri`), `ai-copilot`, `cashflow-calendar`, `companies` (Management Firme), `cash-ledger`, `open-banking`, `dev-admin`, `settings` (cu tab-uri: profile/account/integrations/billing/appearance/notifications), `legal` (privacy/terms), `auth` (sign-in/sign-up, wired la `/api/v1/auth/*`).

Sidebar: `src/components/layout/data/sidebar-data.ts` — adaugă linkuri noi aici.

**Auth**: `src/stores/auth-store.ts` (Zustand) + `src/lib/api-client.ts` (interceptor atașează JWT dacă există token, dar backend nu-l cere încă pe rutele vechi — vezi `01-ARHITECTURA.md`).

## Pornire locală
```bash
# Backend
cd plati-ai
venv/Scripts/python.exe -m uvicorn main:app --host 0.0.0.0 --port 8000
# FĂRĂ --reload — restart manual obligatoriu după orice edit .py

# Frontend
cd plati-ai/GUI/shadcn-admin-main
npm run dev   # port 5173
```
DB: PostgreSQL local trebuie să ruleze, `DATABASE_URL` în `.env`. Tabele noi create automat la pornirea backend-ului (`create_all()`), dar necesită ca modelul să fie IMPORTAT (vezi `02-BACKEND.md`).

Ngrok (necesar DOAR pt. Twilio WhatsApp și Salt Edge callbacks — nu pt. dezvoltare normală):
```bash
ngrok http --url=your-subdomain.ngrok-free.dev 8000
```
Domeniul static ngrok e deja configurat (cont autentificat local) — dacă tunelul cade, doar repornește comanda, URL-ul rămâne același.

## Verificare rapidă că totul merge
```bash
curl http://localhost:8000/health
curl http://localhost:5173  # ar trebui 200
```

## Greșeli frecvente de evitat (întâlnite direct în sesiune)
1. **Editezi `.py`, uiți să repornești uvicorn** → codul vechi rulează silențios, bug-urile par să nu se repare.
2. **Ștergi un rând cu FK dependent** (ex: `Invoice` cu un `Payment` legat) fără să ștergi întâi copilul — SQLAlchemy NU ordonează automat DELETE-uri fără `Relationship()` ORM explicită între modele. Soluție: șterge copilul cu commit separat, apoi părintele.
3. **Variabile shell NU persistă între apeluri Bash separate** (fiecare tool call = shell nou) — dacă ai nevoie de o valoare într-un pas ulterior, fă totul într-un singur bloc de comandă.
4. **`preview_click`/click JS simulat nu declanșează mereu handlerele React** — dacă un test de UI pare să nu facă nimic, verifică network tab-ul înainte să presupui că feature-ul e stricat.
