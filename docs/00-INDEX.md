# Plăți AI — Documentație tehnică (handoff)

Citește în ordine:
1. **01-ARHITECTURA.md** — stack, structură, Mock Engine, decizii importante
2. **02-BACKEND.md** — modele, fluxuri, endpoint-uri
3. **03-SALTEDGE.md** — Open Banking, cea mai complexă integrare, toate bug-urile reale găsite
4. **04-FRONTEND-SI-SETUP.md** — structură React, cum pornești local, greșeli de evitat

Pt. business/funcțional (fără tehnic), vezi `HANDOFF.md` din root-ul `plati-ai/`.

## TODO / gapuri cunoscute, prioritizate
1. **Salt Edge: verificare semnătură callback neimplementată** (fail-closed) — webhook-urile automate sunt respinse, trebuie refresh manual din GUI. Vezi `03-SALTEDGE.md`.
2. **Auth (JWT) neimpus pe rutele vechi** — decizie deliberată de MVP, dar trebuie cuplat înainte de multi-tenant real/lansare publică.
3. **ANAF**: doar profilul firmei e real (webservice oficial gratuit). Financiare istorice + căutare firme rămân mock — sursă gratuită alternativă (data.gov.ro/Ministerul Finanțelor) identificată dar neverificată complet (blocaje de rețea în sandbox-ul de dezvoltare).
4. **Oblio, WhatsApp Meta Cloud, Resend, Stripe** — toate mock, așteaptă credențiale reale de la user.
5. **ANAF SPV automation + Salt Edge PISP inițial** — amânate explicit de user pt. "mai târziu, cu un coder adevărat".
