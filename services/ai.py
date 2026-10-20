"""
Integrare AI — extragere structurată de facturi + Chat AI peste DB.

Suportă doi provideri, comutabili prin AI_PROVIDER în .env:
  - "gemini": cloud (Google), rapid și precis, dar supus cotelor/latenței API-ului.
  - "ollama": 100% local (services/ollama_client.py), fără cotă/cost extern, pe GPU propriu.

Funcțiile publice de mai jos sunt singurul punct de intrare folosit de main.py — ele
doar rutează spre implementarea Gemini (din acest fișier) sau spre services/ollama_client.py,
în funcție de settings.ai_provider. main.py nu știe și nu-i pasă care provider e activ.
"""
import asyncio
import json
import logging
from datetime import date

from google import genai
from google.genai import types
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlalchemy import text as sql_text
from sqlmodel import select

from config import settings
from models import Invoice, Task
from schemas import ComandaCasa, ExtractedTask, InvoiceExtractionSchema, ScreenshotClassification
from services import ollama_client

logger = logging.getLogger("ai_service")

_ZILE_RO = ["Luni", "Marți", "Miercuri", "Joi", "Vineri", "Sâmbătă", "Duminică"]
_LUNI_RO = [
    "", "Ianuarie", "Februarie", "Martie", "Aprilie", "Mai", "Iunie",
    "Iulie", "August", "Septembrie", "Octombrie", "Noiembrie", "Decembrie",
]


def _data_referinta_ro() -> str:
    """Data curentă, formatată în română — folosită ca ancoră pentru AI când
    trebuie să calculeze date relative ('luni', 'mâine', 'peste 3 zile')."""
    azi = date.today()
    return f"{_ZILE_RO[azi.weekday()]}, {azi.day} {_LUNI_RO[azi.month]} {azi.year}"

_client: genai.Client | None = None

# Facturile primite (WhatsApp, upload manual) pot fi PDF sau poză/scan (JPEG, PNG) —
# Gemini acceptă ambele ca input vizual pentru extragere structurată. Ollama primește
# doar imagini rasterizate — PDF-urile sunt convertite automat (services/ollama_client.py).
MIME_TYPES_ACCEPTATE = {
    "application/pdf",
    "image/png",
    "image/jpeg",
    "image/webp",
}


def get_client() -> genai.Client:
    global _client
    if _client is None:
        _client = genai.Client(api_key=settings.gemini_api_key)
    return _client


# ---------------------------------------------------------------------------
# DISPATCHERE PUBLICE — singurul punct de intrare folosit de main.py
# ---------------------------------------------------------------------------

async def extraie_factura(file_bytes: bytes, mime_type: str) -> InvoiceExtractionSchema:
    if settings.ai_provider == "ollama":
        return await ollama_client.extraie_factura(file_bytes, mime_type)
    return await _extraie_factura_gemini(file_bytes, mime_type)


async def raspunde_intrebare_financiara(
    session: AsyncSession, tenant_id: str, intrebare_utilizator: str
) -> str:
    if settings.ai_provider == "ollama":
        return await ollama_client.raspunde_intrebare_financiara(session, tenant_id, intrebare_utilizator)
    return await _raspunde_intrebare_financiara_gemini(session, tenant_id, intrebare_utilizator)


async def extrage_task_din_text(text_transcris: str) -> ExtractedTask:
    if settings.ai_provider == "ollama":
        return await ollama_client.extrage_task_din_text(text_transcris)
    return await _extrage_task_din_text_gemini(text_transcris)


async def extrage_comanda_casa(text: str) -> ComandaCasa:
    """Registru de Casă: parsează o mișcare de numerar dintr-un mesaj vocal/text —
    ex: „Am plătit 80 de lei din casă pentru curier”."""
    return await _extrage_comanda_casa_gemini(text)


async def extrage_task_din_imagine(image_bytes: bytes, mime_type: str) -> ExtractedTask:
    if settings.ai_provider == "ollama":
        return await ollama_client.extrage_task_din_imagine(image_bytes, mime_type)
    return await _extrage_task_din_imagine_gemini(image_bytes, mime_type)


async def clasifica_screenshot(image_bytes: bytes, mime_type: str) -> ScreenshotClassification:
    if settings.ai_provider == "ollama":
        return await ollama_client.clasifica_screenshot(image_bytes, mime_type)
    return await _clasifica_screenshot_gemini(image_bytes, mime_type)


async def chat_financiar_copilot(
    session: AsyncSession, tenant_id: str, intrebare: str
) -> tuple[str | None, dict | None]:
    if settings.ai_provider == "ollama":
        return await ollama_client.chat_financiar_copilot(session, tenant_id, intrebare)
    return await _chat_financiar_copilot_gemini(session, tenant_id, intrebare)


# ---------------------------------------------------------------------------
# IMPLEMENTARE GEMINI (cloud) — folosită doar când AI_PROVIDER=gemini
# ---------------------------------------------------------------------------

async def _extraie_factura_gemini(file_bytes: bytes, mime_type: str) -> InvoiceExtractionSchema:
    """Trimite fișierul (PDF sau imagine) către Gemini și forțează un output JSON conform
    schemei stricte (Structured Outputs) — fără parsare fragilă de text liber.
    """
    client = get_client()

    def _call() -> str:
        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=[
                types.Part.from_bytes(data=file_bytes, mime_type=mime_type),
                "Extrage datele structurate din această factură. Dacă un câmp lipsește, "
                "lasă-l null (nu inventa valori).",
            ],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=InvoiceExtractionSchema,
            ),
        )
        return response.text

    raw_json = await asyncio.to_thread(_call)
    return InvoiceExtractionSchema.model_validate_json(raw_json)


_SCHEMA_DESCRIERE = """
Tabela `invoices` (facturi primite) are coloanele:
  tenant_id (uuid), nume_furnizor (text), cui_furnizor (text), numar_factura (text),
  suma_totala (float), tva (float), moneda (text), data_emitere (date),
  data_scadenta (date), status_plata (text: 'neplatit' | 'in_asteptare' | 'platit'), creat_la (timestamp)
"""

_SQL_SYSTEM_PROMPT = f"""
Ești un generator de interogări PostgreSQL read-only.
{_SCHEMA_DESCRIERE}
Reguli stricte:
- Generezi DOAR o singură instrucțiune SELECT, nimic altceva (fără explicații, fără markdown).
- Interogarea trebuie să filtreze mereu după tenant_id = :tenant_id (parametru deja legat).
- Nu folosi niciodată INSERT, UPDATE, DELETE, DROP, ALTER sau alte comenzi de scriere.
"""

_CUVINTE_INTERZISE = ("insert", "update", "delete", "drop", "alter", "truncate", ";--", "grant", "revoke")


async def _raspunde_intrebare_financiara_gemini(
    session: AsyncSession, tenant_id: str, intrebare_utilizator: str
) -> str:
    """FEATURE A: transformă o întrebare în limbaj natural într-un query SQL sigur (doar
    SELECT, filtrat pe tenant), îl rulează și formatează rezultatul pentru WhatsApp.
    """
    client = get_client()

    sql_response = await asyncio.to_thread(
        client.models.generate_content,
        model=settings.gemini_model,
        contents=[_SQL_SYSTEM_PROMPT, f"Întrebare: {intrebare_utilizator}"],
    )
    sql_query = (sql_response.text or "").strip().strip("`")
    if sql_query.lower().startswith("sql"):
        sql_query = sql_query[3:].strip()

    if not sql_query.lower().startswith("select"):
        return "Nu am putut interpreta întrebarea ca o cerere de raportare validă."

    if any(cuvant in sql_query.lower() for cuvant in _CUVINTE_INTERZISE):
        logger.warning("Query SQL blocat (posibil periculos): %s", sql_query)
        return "Interogarea generată nu a trecut de verificările de siguranță."

    try:
        result = await session.execute(sql_text(sql_query), {"tenant_id": tenant_id})
        rows = [dict(row._mapping) for row in result.fetchall()]
    except Exception:
        logger.exception("Eroare la rularea query-ului generat de AI: %s", sql_query)
        return "Am întâmpinat o eroare la calcularea răspunsului. Încearcă să reformulezi întrebarea."

    format_response = await asyncio.to_thread(
        client.models.generate_content,
        model=settings.gemini_model,
        contents=[
            "Formatează frumos, scurt și în română, ca mesaj WhatsApp, următorul rezultat "
            f"pentru întrebarea '{intrebare_utilizator}': {json.dumps(rows, default=str)}"
        ],
    )
    return (format_response.text or "").strip()


def _prompt_extractie_task(context_specific: str) -> str:
    return (
        f"Data de referință este {_data_referinta_ro()}. Calculează orice dată relativă "
        "menționată (ex: 'luni', 'mâine', 'peste 3 zile', 'vinerea viitoare') pornind de la "
        "această dată de referință, nu de la cunoștințele tale interne despre dată.\n\n"
        f"{context_specific}"
    )


async def _extrage_task_din_text_gemini(text_transcris: str) -> ExtractedTask:
    """Mesaj vocal transcris (faster-whisper) -> task structurat, cu date relative corecte."""
    client = get_client()
    prompt = _prompt_extractie_task(
        f'Extrage un task acționabil din acest mesaj vocal transcris:\n"{text_transcris}"'
    )

    def _call() -> str:
        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=[prompt],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=ExtractedTask,
            ),
        )
        return response.text

    raw_json = await asyncio.to_thread(_call)
    return ExtractedTask.model_validate_json(raw_json)


async def _extrage_comanda_casa_gemini(text: str) -> ComandaCasa:
    """Mesaj vocal/text transcris -> mișcare de Registru de Casă structurată. Dacă
    textul nu descrie clar o sumă și o mișcare de bani, Gemini poate genera valori
    incoerente — validarea strictă a schemei (suma_ron: float obligatoriu) prinde
    asta, iar apelantul (main.py) tratează excepția ca „nu e o comandă de casă”."""
    client = get_client()
    prompt = (
        "Extrage o mișcare de Registru de Casă (bani cash, nu prin bancă) din acest "
        f"mesaj:\n\"{text}\"\nDacă mesajul nu descrie clar o plată/încasare cash cu o "
        "sumă precisă, extrage cea mai plauzibilă interpretare — validarea se face "
        "separat de apelant."
    )

    def _call() -> str:
        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=[prompt],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=ComandaCasa,
            ),
        )
        return response.text

    raw_json = await asyncio.to_thread(_call)
    return ComandaCasa.model_validate_json(raw_json)


async def _extrage_task_din_imagine_gemini(image_bytes: bytes, mime_type: str) -> ExtractedTask:
    """Screenshot (SMS bancar, notificare, email) -> task structurat, via Gemini Vision."""
    client = get_client()
    prompt = _prompt_extractie_task(
        "Analizează acest screenshot — poate fi un SMS bancar, o notificare push sau un "
        "email. Identifică automat contextul (ex: plată card, factură scadentă, mesaj de "
        "la un furnizor) și extrage un task acționabil din el."
    )

    def _call() -> str:
        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=[types.Part.from_bytes(data=image_bytes, mime_type=mime_type), prompt],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=ExtractedTask,
            ),
        )
        return response.text

    raw_json = await asyncio.to_thread(_call)
    return ExtractedTask.model_validate_json(raw_json)


async def _clasifica_screenshot_gemini(image_bytes: bytes, mime_type: str) -> ScreenshotClassification:
    """Endpoint unic din Shortcut-ul iOS: userul face poză la orice (factură, mesaj cu o
    întâlnire, sau ceva trimis din greșeală) fără să aleagă tipul — Gemini Vision decide
    dacă e o factură, un task, sau conținut irelevant, înainte să rutăm mai departe."""
    client = get_client()

    def _call() -> str:
        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=[
                types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
                "Clasifică acest screenshot/poză conform schemei. E o factură/chitanță de "
                "plătit? Conține o informație acționabilă (întâlnire, termen, memento)? "
                "Sau e irelevant (fără nicio informație utilă)?",
            ],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=ScreenshotClassification,
            ),
        )
        return response.text

    raw_json = await asyncio.to_thread(_call)
    return ScreenshotClassification.model_validate_json(raw_json)


_CREATE_INVOICE_TOOL = types.Tool(
    function_declarations=[
        types.FunctionDeclaration(
            name="create_invoice",
            description=(
                "Emite o factură nouă către un client. Apelează acest tool DOAR când "
                "utilizatorul cere explicit emiterea/generarea unei facturi (ex: 'emite o "
                "factură pentru Firma X, 1500 RON, pentru consultanță, scadentă vineri'). "
                "Pentru orice altă întrebare (raportare, situație facturi, taxe), NU apela "
                "tool-ul — răspunde direct cu text."
            ),
            parameters=types.Schema(
                type=types.Type.OBJECT,
                properties={
                    "client_name": types.Schema(
                        type=types.Type.STRING, description="Numele clientului facturat"
                    ),
                    "amount": types.Schema(
                        type=types.Type.NUMBER, description="Suma totală de facturat, în RON"
                    ),
                    "description": types.Schema(
                        type=types.Type.STRING,
                        description="Descrierea serviciilor sau produselor facturate",
                    ),
                    "due_date": types.Schema(
                        type=types.Type.STRING,
                        description=(
                            "Data scadenței facturii, format YYYY-MM-DD, calculată relativ "
                            "la data de referință dacă userul spune 'vineri', 'în 10 zile' etc."
                        ),
                    ),
                },
                required=["client_name", "amount", "description", "due_date"],
            ),
        )
    ]
)


async def _chat_financiar_copilot_gemini(
    session: AsyncSession, tenant_id: str, intrebare: str
) -> tuple[str | None, dict | None]:
    """FEATURE D: AI Copilot financiar — construiește un context text compact din toate
    facturile și task-urile firmei și răspunde contextual la întrebarea utilizatorului.

    Suportă TOOL CALLING: dacă Gemini detectează intenția de emitere a unei facturi, nu
    întoarce text, ci un tool_call `{"name": "create_invoice", "args": {...}}` — main.py
    execută efectiv crearea facturii și confirmă rezultatul. Returnează un tuplu
    `(text_raspuns, tool_call)`, exact unul dintre cele două fiind non-None.
    """
    invoices = (
        await session.execute(select(Invoice).where(Invoice.tenant_id == tenant_id))
    ).scalars().all()
    tasks = (
        await session.execute(select(Task).where(Task.tenant_id == tenant_id))
    ).scalars().all()

    context_facturi = "\n".join(
        f"- [{'FACTURĂ EMISĂ către client' if inv.tip_factura.value == 'emisa' else 'FACTURĂ PRIMITĂ de la furnizor'}] "
        f"{inv.nume_client if inv.tip_factura.value == 'emisa' else inv.nume_furnizor} | "
        f"factura {inv.numar_factura} | {inv.suma_totala} {inv.moneda} | "
        f"data emiterii {inv.data_emitere} | scadentă {inv.data_scadenta or 'N/A'} | status: {inv.status_plata.value}"
        for inv in invoices
    ) or "(nicio factură înregistrată)"

    context_taskuri = "\n".join(
        f"- {t.titlu_task} | limită {t.data_limita} {t.ora_limita or ''} | "
        f"prioritate {t.prioritate.value} | status {t.status_task.value}"
        for t in tasks
    ) or "(niciun task înregistrat)"

    prompt = f"""Ești asistentul AI Copilot Financiar al aplicației Plăți AI. Data de referință este {_data_referinta_ro()}.
Răspunde ca un contabil priceput, în română, concis și la obiect.

IMPORTANT: fiecare factură de mai jos e marcată explicit ca "FACTURĂ EMISĂ" (venit — noi
către un client) sau "FACTURĂ PRIMITĂ" (cheltuială — de la un furnizor către noi). Nu le
confunda: "facturi emise" înseamnă STRICT cele marcate EMISĂ, nu toate facturile.

FACTURI ÎNREGISTRATE:
{context_facturi}

TASK-URI ÎNREGISTRATE:
{context_taskuri}

ÎNTREBAREA UTILIZATORULUI: {intrebare}
"""

    client = get_client()
    response = await asyncio.to_thread(
        client.models.generate_content,
        model=settings.gemini_model,
        contents=[prompt],
        config=types.GenerateContentConfig(tools=[_CREATE_INVOICE_TOOL]),
    )

    candidate = response.candidates[0] if response.candidates else None
    if candidate and candidate.content and candidate.content.parts:
        for part in candidate.content.parts:
            if part.function_call:
                return None, {
                    "name": part.function_call.name,
                    "args": dict(part.function_call.args),
                }

    return (response.text or "").strip(), None
