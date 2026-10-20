"""
Modelele bazei de date (SQLModel) — arhitectură Multi-Tenant.
Fiecare tabelă critică e legată de un `tenant_id` pentru izolarea datelor între firme.
"""
import enum
import uuid
from datetime import date, datetime
from typing import Optional

from sqlmodel import Field, Relationship, SQLModel, UniqueConstraint


def _uuid() -> uuid.UUID:
    return uuid.uuid4()


class VectorFiscal(str, enum.Enum):
    MICRO = "micro"
    PROFIT = "profit"


class StatusPlata(str, enum.Enum):
    NEPLATIT = "neplatit"
    IN_ASTEPTARE_APROBARE_BT = "in_asteptare_aprobare_bt"
    PLATIT = "platit"


class PrioritateTask(str, enum.Enum):
    URGENT = "urgent"
    MEDIU = "mediu"
    SCAZUT = "scazut"


class StatusTask(str, enum.Enum):
    ACTIV = "activ"
    FINALIZAT = "finalizat"


class TipFactura(str, enum.Enum):
    PRIMITA = "primita"  # cheltuială — de la un furnizor către noi (PDF/WhatsApp/upload)
    EMISA = "emisa"  # venit — de la noi către un client (chat AI sau formular manual)


class Tenant(SQLModel, table=True):
    __tablename__ = "tenants"

    id: uuid.UUID = Field(default_factory=_uuid, primary_key=True)
    nume_firma: str
    cui: str = Field(index=True, unique=True)
    creat_la: datetime = Field(default_factory=datetime.utcnow)

    settings: Optional["TenantSettings"] = Relationship(
        back_populates="tenant", sa_relationship_kwargs={"uselist": False}
    )
    invoices: list["Invoice"] = Relationship(back_populates="tenant")


class TenantSettings(SQLModel, table=True):
    __tablename__ = "tenant_settings"

    id: uuid.UUID = Field(default_factory=_uuid, primary_key=True)
    tenant_id: uuid.UUID = Field(foreign_key="tenants.id", unique=True, index=True)

    # Cheile Oblio sunt stocate criptate (AES-256-GCM) — vezi services/crypto.py.
    # Nu se scrie/citește niciodată plaintext direct din/în DB.
    encrypted_oblio_email: Optional[str] = None
    encrypted_oblio_api_key: Optional[str] = None

    vector_fiscal: VectorFiscal = Field(default=VectorFiscal.MICRO)

    # Numărul WhatsApp asociat firmei (format internațional fără '+'), folosit pentru
    # rutarea multi-tenant a mesajelor primite pe webhook.
    whatsapp_phone_number: Optional[str] = Field(default=None, index=True)

    # Total încasări simulate pe trimestrul curent (T2 2026), folosit de
    # services/fiscal.py pentru impozitul trimestrial, bilanțul de dividende și
    # monitorizarea pragului legal de TVA (300.000 RON). Valoare inițială
    # deliberat aproape de prag, ca să declanșeze alerta de avertizare în demo.
    incasari_t2_ron: float = Field(default=265_000.0)

    # IBAN-ul PROPRIU al firmei, folosit ca beneficiar pe QR-ul EPC al facturilor
    # EMISE către clienți (spre deosebire de iban_furnizor de pe Invoice, care la
    # facturile primite aparține furnizorului, nu nouă).
    iban_incasare: Optional[str] = Field(default="RO14BTRL01301205N036999XX")

    # Sold curent estimat (introdus manual în Setări) — punctul de plecare pentru
    # calculul de runway/cashflow predictiv (services/fiscal.py:calculeaza_runway).
    sold_curent_ron: float = Field(default=15_000.0)

    # Email-ul contabilei — destinația exportului lunar automat (services/resend_client.py).
    email_contabila: Optional[str] = None

    tenant: Tenant = Relationship(back_populates="settings")


class Invoice(SQLModel, table=True):
    __tablename__ = "invoices"
    __table_args__ = (
        # Anti-Duplicate Shield la nivel de DB: aceeași factură (furnizor + serie/număr)
        # nu poate fi înregistrată de două ori pentru aceeași firmă. Verificarea de la
        # nivel de aplicație (main.py:_verifica_duplicat) prinde asta ÎNAINTE de insert,
        # cu un mesaj prietenos — constraint-ul e ultima linie de apărare, nu prima.
        UniqueConstraint("tenant_id", "cui_furnizor", "numar_factura", name="uq_invoice_furnizor_serie"),
    )

    id: uuid.UUID = Field(default_factory=_uuid, primary_key=True)
    tenant_id: uuid.UUID = Field(foreign_key="tenants.id", index=True)

    tip_factura: TipFactura = Field(default=TipFactura.PRIMITA, index=True)

    # Pentru facturi PRIMITE: numele/CUI/IBAN aparțin furnizorului.
    # Pentru facturi EMISE: numele/CUI/IBAN aparțin firmei NOASTRE (beneficiarul QR-ului
    # de plată), iar `nume_client` ține numele clientului căruia îi facturăm.
    nume_furnizor: str
    cui_furnizor: Optional[str] = Field(default=None, index=True)
    iban_furnizor: Optional[str] = None
    nume_client: Optional[str] = Field(default=None, index=True)
    descriere: Optional[str] = None

    # Telefon WhatsApp al clientului (doar facturi EMISE) — folosit de butonul de
    # recuperare creanțe 1-Tap, care generează un link wa.me precompletat cu suma
    # restantă și IBAN-ul de încasare, gata de trimis din GUI cu un singur click.
    telefon_client: Optional[str] = None

    # Categorie de cheltuială dedusă automat de AI la extragere (facturi PRIMITE) —
    # ex: combustibil, protocol, birotica, utilitati, marketing, altele — pentru
    # arhivare directă la cheltuieli deductibile fără triaj manual.
    categorie_cheltuiala: Optional[str] = None

    # Bon fiscal (nu factură propriu-zisă) — sub-tip al facturilor PRIMITE, cu regim
    # de deductibilitate diferit (vezi deductibility_pct mai jos).
    este_bon: bool = False

    # Deductibilitate cheltuială auto (combustibil, reparații): 50 sau 100 la sută.
    # NULL = „în așteptare confirmare" — implicit pentru orice cheltuială categorisită
    # „combustibil" de AI la extragere, până userul răspunde pe WhatsApp cu „50”/„100”
    # (vezi main.py: _proceseaza_text_twilio -> detectare răspuns deductibilitate).
    deductibility_pct: Optional[int] = None

    # Bifat când factura a fost deja inclusă într-un export SAGA trimis — evită
    # duplicarea aceleiași facturi în exporturi lunare succesive.
    status_saga: bool = False

    numar_factura: str
    suma_totala: float
    tva: float = 0.0
    moneda: str = "RON"

    data_emitere: date
    data_scadenta: Optional[date] = None

    status_plata: StatusPlata = Field(default=StatusPlata.NEPLATIT, index=True)

    # ID-ul documentului întors de Oblio (real sau mock) după înregistrare.
    oblio_document_id: Optional[str] = None

    # Trasabilitate: id-ul mesajului WhatsApp care a generat această factură.
    sursa_whatsapp_message_id: Optional[str] = None

    # QR code EPC069-12 (plată SEPA), generat automat la extragere — vezi
    # services/qr.py. Stocat ca data URI PNG base64 (VARCHAR fără limită în
    # Postgres), gata de afișat direct în <img src=...>.
    qr_code_base64: Optional[str] = None

    creat_la: datetime = Field(default_factory=datetime.utcnow)

    tenant: Tenant = Relationship(back_populates="invoices")


class Task(SQLModel, table=True):
    __tablename__ = "tasks"

    id: uuid.UUID = Field(default_factory=_uuid, primary_key=True)
    tenant_id: uuid.UUID = Field(foreign_key="tenants.id", index=True)

    titlu_task: str
    context_detaliat: Optional[str] = None

    data_limita: date
    ora_limita: Optional[str] = None

    prioritate: PrioritateTask = Field(default=PrioritateTask.MEDIU, index=True)
    status_task: StatusTask = Field(default=StatusTask.ACTIV, index=True)

    # Trasabilitate: cum a ajuns task-ul în sistem (voce, screenshot, manual).
    sursa: Optional[str] = None

    creat_la: datetime = Field(default_factory=datetime.utcnow)


class DebugRequestLog(SQLModel, table=True):
    """Jurnal complet al fiecărui request de ingestie primit din orice canal — WhatsApp
    (Twilio) sau Shortcut-ul iOS (/api/v1/smart-screenshot, /api/v1/vision-task,
    /api/v1/voice-task) — payload-ul + ce am detectat/extras + rezultatul procesării.
    Sursa de adevăr pentru pagina „Debug" din GUI, ca să vezi exact ce a ajuns și de unde,
    indiferent de canal."""

    __tablename__ = "debug_request_logs"

    id: uuid.UUID = Field(default_factory=_uuid, primary_key=True)
    primit_la: datetime = Field(default_factory=datetime.utcnow, index=True)

    # De unde a venit request-ul.
    sursa: str = Field(default="twilio_whatsapp", index=True)  # twilio_whatsapp | iphone_shortcut
    from_number: str

    # Payload brut (numărul de telefon pentru Twilio, numele fișierului pentru Shortcut).
    body: Optional[str] = None
    num_media: int = 0
    media_url: Optional[str] = None
    media_content_type: Optional[str] = None

    # Ce am dedus/făcut din el.
    tip_detectat: str = "necunoscut"  # factura_pdf | factura_imagine | voce | text | irelevant | necunoscut
    text_transcris: Optional[str] = None  # doar pentru mesajele vocale (Whisper)
    succes: bool = True
    mesaj_confirmare: Optional[str] = None  # ce am trimis înapoi (WhatsApp) sau răspuns API (Shortcut)
    eroare: Optional[str] = None
    durata_ms: Optional[int] = None


class TipFirmaMonitorizata(str, enum.Enum):
    PROFIL_PROPRIU = "profil_propriu"
    COMPETITOR = "competitor"


class MonitoredCompany(SQLModel, table=True):
    """Firme onboardate (profilul propriu al firmei) sau urmărite ca și competitori
    (,,Stalker Fiscal") — date trase de la demoanaf.ro (services/anaf_client.py) și
    cache-uite local ca să nu batem API-ul extern la fiecare afișare."""

    __tablename__ = "monitored_companies"

    id: uuid.UUID = Field(default_factory=_uuid, primary_key=True)
    tenant_id: uuid.UUID = Field(foreign_key="tenants.id", index=True)

    cui: str = Field(index=True)
    denumire: str
    nr_reg_com: Optional[str] = None
    adresa: Optional[str] = None
    cod_caen: Optional[str] = None
    descriere_caen: Optional[str] = None
    stare: str = "activa"
    platitor_tva: bool = False

    tip: TipFirmaMonitorizata = Field(default=TipFirmaMonitorizata.COMPETITOR, index=True)

    # Cache JSON al ultimului istoric financiar tras (list[FinancialYear], serializat) —
    # evită un apel ANAF nou la fiecare randare a graficului de comparație.
    date_financiare_json: Optional[str] = None

    creat_la: datetime = Field(default_factory=datetime.utcnow)


class TipMiscareCasa(str, enum.Enum):
    INCASARE = "incasare"
    PLATA = "plata"


class CashLedger(SQLModel, table=True):
    """Registrul de Casă virtual — mișcări de numerar (nu prin bancă) raportate prin
    WhatsApp, voce sau text (ex: „Am plătit 80 de lei din casă pentru curier").
    Soldul curent = suma tuturor încasărilor minus suma tuturor plăților, calculat
    live (services/cash_ledger.py:calculeaza_sold_casa), nu stocat separat, ca să nu
    poată intra niciodată în desincronizare cu mișcările efective."""

    __tablename__ = "cash_ledger"

    id: uuid.UUID = Field(default_factory=_uuid, primary_key=True)
    tenant_id: uuid.UUID = Field(foreign_key="tenants.id", index=True)

    tip: TipMiscareCasa = Field(index=True)
    suma_ron: float
    descriere: Optional[str] = None

    # Trasabilitate: cum a ajuns mișcarea în sistem (voce, text, manual).
    sursa: Optional[str] = None

    creat_la: datetime = Field(default_factory=datetime.utcnow, index=True)


class User(SQLModel, table=True):
    """Cont de utilizator — autentificare pe email+parolă (bcrypt), legat de un
    Tenant. Momentan endpoint-urile existente din main.py folosesc încă
    `_tenant_implicit()` (tenant unic, hardcodat) pentru compatibilitate cu tot ce
    e deja construit — User/auth sunt un strat ADITIV (register/login funcționează
    și emit JWT), nu impus încă drept middleware obligatoriu pe rutele vechi. Cuplarea
    completă (fiecare request cere token valid) e o decizie separată, ulterioară."""

    __tablename__ = "users"

    id: uuid.UUID = Field(default_factory=_uuid, primary_key=True)
    tenant_id: uuid.UUID = Field(foreign_key="tenants.id", index=True)

    email: str = Field(index=True, unique=True)
    parola_hash: str

    # Telefon WhatsApp — folosit pentru maparea mesajelor primite la user/tenant.
    telefon_whatsapp: Optional[str] = Field(default=None, unique=True, index=True)


class StatusConexiuneBancara(str, enum.Enum):
    IN_ASTEPTARE = "in_asteptare"  # connect_url generat, userul n-a terminat încă Widget-ul
    ACTIVA = "activa"
    EROARE = "eroare"
    REVOCATA = "revocata"


class BankConnection(SQLModel, table=True):
    """O legătură Open Banking (Salt Edge AIS) între tenant și o bancă reală, prin
    consimțământul PSD2 al userului — 1 tenant poate avea mai multe conturi/bănci
    conectate. `saltedge_connection_id`/`saltedge_customer_id` sunt ID-urile Salt Edge
    (string, pot depăși precizia int64 în JS/JSON, de-aia sunt stocate ca text)."""

    __tablename__ = "bank_connections"

    id: uuid.UUID = Field(default_factory=_uuid, primary_key=True)
    tenant_id: uuid.UUID = Field(foreign_key="tenants.id", index=True)

    saltedge_customer_id: str = Field(index=True)
    saltedge_connection_id: Optional[str] = Field(default=None, index=True)
    nume_provider: Optional[str] = None  # ex: "Banca Transilvania (Sandbox)"
    status: StatusConexiuneBancara = Field(default=StatusConexiuneBancara.IN_ASTEPTARE, index=True)

    creat_la: datetime = Field(default_factory=datetime.utcnow)
    ultima_sincronizare: Optional[datetime] = None


class BankAccount(SQLModel, table=True):
    """Un cont bancar real, sincronizat via AIS de la o BankConnection."""

    __tablename__ = "bank_accounts"

    id: uuid.UUID = Field(default_factory=_uuid, primary_key=True)
    tenant_id: uuid.UUID = Field(foreign_key="tenants.id", index=True)
    bank_connection_id: uuid.UUID = Field(foreign_key="bank_connections.id", index=True)

    saltedge_account_id: str = Field(index=True, unique=True)
    nume: Optional[str] = None
    iban: Optional[str] = None
    sold_curent: float = 0.0
    moneda: str = "RON"

    creat_la: datetime = Field(default_factory=datetime.utcnow)


class BankTransaction(SQLModel, table=True):
    """O tranzacție reală, sincronizată via AIS — folosită pentru reconciliere automată
    (matching cu facturile din `invoices`, ca să știm ce s-a plătit efectiv, fără să mai
    depindem de statusul manual introdus)."""

    __tablename__ = "bank_transactions"
    __table_args__ = (
        UniqueConstraint("saltedge_transaction_id", name="uq_bank_transaction_saltedge_id"),
    )

    id: uuid.UUID = Field(default_factory=_uuid, primary_key=True)
    tenant_id: uuid.UUID = Field(foreign_key="tenants.id", index=True)
    bank_account_id: uuid.UUID = Field(foreign_key="bank_accounts.id", index=True)

    saltedge_transaction_id: str = Field(index=True)
    suma: float
    moneda: str = "RON"
    descriere: Optional[str] = None
    data_tranzactie: date

    # Setat dacă am reușit să potrivim automat tranzacția cu o factură existentă
    # (nume furnizor + sumă, marjă de eroare mică) — vezi services/reconciliere.py.
    matched_invoice_id: Optional[uuid.UUID] = Field(default=None, foreign_key="invoices.id")

    creat_la: datetime = Field(default_factory=datetime.utcnow)


class StatusPlataPIS(str, enum.Enum):
    IN_ASTEPTARE = "in_asteptare"  # payment_url generat, userul nu a confirmat încă în Widget
    PROCESARE = "procesare"
    EXECUTATA = "executata"
    ESUATA = "esuata"


class Payment(SQLModel, table=True):
    """O plată inițiată automat către un furnizor prin Salt Edge PIS — userul confirmă
    o singură dată în Widget (autentificare + consimțământ bancă), restul e automat.
    Legată 1-la-1 de o Invoice (nu poți iniția două plăți active pt. aceeași factură)."""

    __tablename__ = "payments"

    id: uuid.UUID = Field(default_factory=_uuid, primary_key=True)
    tenant_id: uuid.UUID = Field(foreign_key="tenants.id", index=True)
    invoice_id: uuid.UUID = Field(foreign_key="invoices.id", index=True, unique=True)

    saltedge_payment_id: Optional[str] = Field(default=None, index=True)
    status: StatusPlataPIS = Field(default=StatusPlataPIS.IN_ASTEPTARE, index=True)

    suma: float
    moneda: str = "RON"
    iban_creditor: str
    nume_creditor: str
    descriere: Optional[str] = None

    eroare: Optional[str] = None
    creat_la: datetime = Field(default_factory=datetime.utcnow)
    actualizat_la: datetime = Field(default_factory=datetime.utcnow)

    creat_la: datetime = Field(default_factory=datetime.utcnow)
