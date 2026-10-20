# Plăți AI — Prezentare platformă (handoff)

*Document de business/funcțional — nu conține detalii tehnice de implementare.*

## Ce este Plăți AI

Plăți AI e un asistent financiar-fiscal pentru antreprenori și SRL-uri mici din
România, care automatizează tot ce înseamnă azi muncă manuală și stres legat de
facturi, taxe și termene: procesare facturi prin poză/WhatsApp, calculul automat
al taxelor, alerte înainte de termene fiscale, și un copilot AI cu care patronul
poate vorbi direct despre situația financiară a firmei.

Ideea centrală: patronul nu completează formulare și nu ține evidența manual —
trimite o poză, o notă vocală sau un mesaj pe WhatsApp, iar sistemul face restul.

## Cui se adresează

Antreprenori și administratori de SRL-uri mici/microîntreprinderi din România,
care nu au departament financiar intern și se bazează pe o contabilă externă —
oameni ocupați, care nu vor să deschidă un soft complicat de contabilitate, dar
vor să știe rapid „cât am de plată", „mai am voie să vând fără să trec pe TVA"
și „ce facturi mai am neplătite".

## Problema pe care o rezolvă

- Facturile primite se pierd prin email/WhatsApp și ajung la contabilă cu întârziere
- Patronii nu urmăresc activ termenele fiscale (salarii, TVA, impozit trimestrial) și
  află de restanțe abia când vine notificarea de penalizare
- Nu există vizibilitate în timp real asupra cheltuielilor, cât mai e până la
  pragul obligatoriu de TVA, sau cât cash rămâne disponibil
- Emiterea de facturi către clienți e un proces separat, manual
- Recuperarea banilor de la clienți întârziați la plată se face „din memorie",
  fără un sistem de reamintire

## Ce poate face platforma azi

### Procesare facturi automată
Trimiți o poză cu o factură (WhatsApp, upload manual, sau direct de pe iPhone
printr-un shortcut de o atingere) și sistemul extrage automat toate datele —
furnizor, sumă, TVA, scadență — fără să tastezi nimic. Facturile sunt clasificate
automat pe categorii de cheltuială (combustibil, protocol, birotică etc.), ceea
ce dă vizibilitate imediată pe „unde se duc banii firmei".

### Emitere facturi către clienți
Din chat, scriind pur și simplu „emite o factură pentru Firma X, 1500 RON,
scadentă vineri", sau dintr-un formular clasic — factura e generată automat, cu
cod QR de plată gata de scanat din aplicația băncii.

### Calendar fiscal inteligent
O privire de ansamblu asupra tuturor termenelor importante ale lunii (salarii,
declarații, impozite), calculate automat din datele reale ale firmei — nu
introduse manual.

### Radar de prag TVA
Alertă vizuală când firma se apropie de plafonul legal de 300.000 RON peste care
devine obligatorie înregistrarea în scopuri de TVA — actualizat live, la fiecare
factură nouă.

### Radar Cashflow (predicție „rămân fără bani")
Proiectează zi cu zi soldul firmei pe următoarele 3 luni, ținând cont de facturi
restante și obligații fiscale fixe, și anunță din timp dacă și când soldul ar
deveni negativ, plus cât e nevoie să încasezi ca să eviți asta. Poate trimite și
o alertă automată pe WhatsApp când situația devine riscantă.

### AI Copilot financiar (chat conversațional)
Un asistent cu care poți discuta liber despre situația firmei — „câte facturi
neplătite am", „cât profit am făcut trimestrul ăsta" — și care înțelege contextul
real din baza de date, nu răspunsuri generice.

### Recuperare creanțe cu un click
Pentru facturile emise și neîncasate, un buton generează instant un mesaj
WhatsApp precompletat către client, cu suma exactă și contul de plată — gata de
trimis, fără să scrii nimic.

### Simulator de optimizare fiscală
Arată în timp real cum o achiziție deductibilă (stoc, echipamente) reduce
impozitul pe dividende — util pentru decizii de sfârșit de trimestru.

### Export automat către contabilă
Toate facturile lunii pot fi trimise automat pe email către contabilă, sau
exportate ca fișier structurat, gata de import în softul ei de contabilitate —
elimină munca manuală de trimis fiecare document separat.

### Task-uri din voce, text sau poze
Orice mesaj vocal, text sau screenshot trimis pe WhatsApp (sau prin shortcut de
iPhone) e transformat automat într-un task cu dată-limită și prioritate — sistemul
recunoaște singur dacă e o factură, un memento sau ceva irelevant, și rutează
corect.

### Management Firme (radar competitori)
Introduci CUI-ul propriei firme și profilul se completează automat (adresă, cod
CAEN, stare la Registrul Comerțului). În plus, poți urmări orice firmă
competitoare după nume/CUI și compara evoluția ei financiară pe ultimii ani cu a
ta, direct într-un grafic.

### Panou tehnic de administrare (echipa internă)
O zonă separată, ascunsă de utilizatorii finali, care permite echipei tehnice
să vadă exact ce se întâmplă în sistem în timp real — utilă pentru testare
înainte de demo-uri și pentru diagnosticarea rapidă a problemelor.

## Ce e „viu" vs ce e demonstrativ acum

Pentru transparență, e important de știut ce funcționează cu date/servicii reale
și ce e încă în etapă demonstrativă (date simulate, dar cu exact aceeași
structură ca varianta reală — comutarea la „real" e o simplă schimbare de
configurare, nu rescriere):

**Complet real, funcțional azi:**
- Extragerea de date din facturi (AI real, nu simulat)
- Primirea de mesaje pe WhatsApp și procesarea lor (integrare reală de test)
- Transcrierea mesajelor vocale
- Toate calculele fiscale, radarul de cashflow, simulatorul de optimizare
- Verificarea datelor unei firme după CUI (conectat la sursa oficială ANAF)

**Demonstrativ (date simulate, gata de comutat pe integrare reală):**
- Înregistrarea facturilor la contabilitate (Oblio)
- Trimiterea de mesaje WhatsApp către clienți în producție (Meta Cloud API)
- Trimiterea de email-uri (Resend)
- Istoricul financiar pe mai mulți ani al firmelor urmărite (necesită fie acces
  plătit la sursa terță identificată, fie o sursă oficială guvernamentală, în curs
  de investigare)

## Ce urmează

- Conectarea istoricului financiar al competitorilor la o sursă oficială/publică
  (Ministerul Finanțelor publică bilanțuri anuale ca date deschise)
- Activarea integrărilor reale (contabilitate, email, WhatsApp de producție) pe
  măsură ce sunt disponibile credențialele/conturile plătite corespunzătoare
- Extinderea către conectarea directă cu contul bancar (Open Banking), pentru
  reconciliere automată a plăților
