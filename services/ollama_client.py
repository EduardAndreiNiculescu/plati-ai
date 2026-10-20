"""
Integrare Ollama (100% local, GPU propriu) — aceleași semnături publice ca services/ai.py,
folosite ca înlocuitor drop-in pentru Gemini când AI_PROVIDER=ollama (vezi config.py).

Vision (extragere facturi, clasificare screenshot, task din imagine): qwen2.5vl:7b.
Text (task din text, chat copilot cu tool-calling, text-to-SQL): qwen2.5:7b-instruct.
"""
import base64
import json
import logging
from datetime import date

import ollama
import pypdfium2 as pdfium
from sqlalchemy import text
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from config import settings
from models import Invoice, Task
from schemas import ExtractedTask, InvoiceExtractionSchema, ScreenshotClassification

logger = logging.getLogger("ollama_service")

_ZILE_RO = ["Luni", "Marți", "Miercuri", "Joi", "Vineri", "Sâmbătă", "Duminică"]
_LUNI_RO = [
    "", "Ianuarie", "Februarie", "Martie", "Aprilie", "Mai", "Iunie",
    "Iulie", "August", "Septembrie", "Octombrie", "Noiembrie", "Decembrie",
]


def _data_referinta_ro() -> str:
    azi = date.today()
    return f"{_ZILE_RO[azi.weekday()]}, {azi.day} {_LUNI_RO[azi.month]} {azi.year}"


_client: ollama.AsyncClient | None = None


def get_client() -> ollama.AsyncClient:
    global _client
    if _client is None:
        _client = ollama.AsyncClient(host=settings.ollama_base_url)
    return _client


def _imagine_pentru_vision(file_bytes: bytes, mime_type: str) -> bytes:
    """Modelele vision din Ollama primesc doar imagini rasterizate (PNG/JPEG), nu PDF —
    spre deosebire de Gemini, care acceptă PDF direct. Randăm prima pagină la 200 DPI."""
    if mime_type != "application/pdf":
        return file_bytes

    pdf = pdfium.PdfDocument(file_bytes)
    pagina = pdf[0]
    bitmap = pagina.render(scale=200 / 72)
    imagine_pil = bitmap.to_pil()
    import io

    buffer = io.BytesIO()
    imagine_pil.save(buffer, format="PNG")
    return buffer.getvalue()


async def _generate_json(model: str, prompt: str, imagine_bytes: bytes | None, schema: type) -> str:
    client = get_client()
    mesaj: dict = {"role": "user", "content": prompt}
    if imagine_bytes is not None:
        mesaj["images"] = [base64.b64encode(imagine_bytes).decode()]

    response = await client.chat(
        model=model,
        messages=[mesaj],
        format=schema.model_json_schema(),
        options={"temperature": 0},
    )
    return response.message.content


async def extraie_factura(file_bytes: bytes, mime_type: str) -> InvoiceExtractionSchema:
    """Extragere structurată de factură — echivalentul local al services.ai.extraie_factura."""
    imagine = _imagine_pentru_vision(file_bytes, mime_type)
    raw_json = await _generate_json(
        settings.ollama_vision_model,
        "Extrage datele structurate din această factură. Dacă un câmp lipsește, "
        "lasă-l null (nu inventa valori). Răspunde STRICT conform schemei JSON date.",
        imagine,
        InvoiceExtractionSchema,
    )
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


async def raspunde_intrebare_financiara(
    session: AsyncSession, tenant_id: str, intrebare_utilizator: str
) -> str:
    """Echivalentul local al services.ai.raspunde_intrebare_financiara (text-to-SQL)."""
    client = get_client()

    sql_response = await client.chat(
        model=settings.ollama_text_model,
        messages=[
            {"role": "system", "content": _SQL_SYSTEM_PROMPT},
            {"role": "user", "content": f"Întrebare: {intrebare_utilizator}"},
        ],
        options={"temperature": 0},
    )
    sql_query = (sql_response.message.content or "").strip().strip("`")
    if sql_query.lower().startswith("sql"):
        sql_query = sql_query[3:].strip()

    if not sql_query.lower().startswith("select"):
        return "Nu am putut interpreta întrebarea ca o cerere de raportare validă."

    if any(cuvant in sql_query.lower() for cuvant in _CUVINTE_INTERZISE):
        logger.warning("Query SQL blocat (posibil periculos): %s", sql_query)
        return "Interogarea generată nu a trecut de verificările de siguranță."

    try:
        result = await session.execute(text(sql_query), {"tenant_id": tenant_id})
        rows = [dict(row._mapping) for row in result.fetchall()]
    except Exception:
        logger.exception("Eroare la rularea query-ului generat de AI: %s", sql_query)
        return "Am întâmpinat o eroare la calcularea răspunsului. Încearcă să reformulezi întrebarea."

    format_response = await client.chat(
        model=settings.ollama_text_model,
        messages=[
            {
                "role": "user",
                "content": (
                    "Formatează frumos, scurt și în română, ca mesaj WhatsApp, următorul rezultat "
                    f"pentru întrebarea '{intrebare_utilizator}': {json.dumps(rows, default=str)}"
                ),
            }
        ],
    )
    return (format_response.message.content or "").strip()


def _prompt_extractie_task(context_specific: str) -> str:
    return (
        f"Data de referință este {_data_referinta_ro()}. Calculează orice dată relativă "
        "menționată (ex: 'luni', 'mâine', 'peste 3 zile', 'vinerea viitoare') pornind de la "
        "această dată de referință, nu de la cunoștințele tale interne despre dată.\n\n"
        f"{context_specific}"
    )


async def extrage_task_din_text(text_transcris: str) -> ExtractedTask:
    """Echivalentul local al services.ai.extrage_task_din_text."""
    prompt = _prompt_extractie_task(
        f'Extrage un task acționabil din acest mesaj vocal transcris:\n"{text_transcris}"\n'
        "Răspunde STRICT conform schemei JSON date."
    )
    raw_json = await _generate_json(settings.ollama_text_model, prompt, None, ExtractedTask)
    return ExtractedTask.model_validate_json(raw_json)


async def extrage_task_din_imagine(image_bytes: bytes, mime_type: str) -> ExtractedTask:
    """Echivalentul local al services.ai.extrage_task_din_imagine."""
    prompt = _prompt_extractie_task(
        "Analizează acest screenshot — poate fi un SMS bancar, o notificare push sau un "
        "email. Identifică automat contextul (ex: plată card, factură scadentă, mesaj de "
        "la un furnizor) și extrage un task acționabil din el. Răspunde STRICT conform "
        "schemei JSON date."
    )
    raw_json = await _generate_json(
        settings.ollama_vision_model, prompt, _imagine_pentru_vision(image_bytes, mime_type), ExtractedTask
    )
    return ExtractedTask.model_validate_json(raw_json)


async def clasifica_screenshot(image_bytes: bytes, mime_type: str) -> ScreenshotClassification:
    """Echivalentul local al services.ai.clasifica_screenshot."""
    raw_json = await _generate_json(
        settings.ollama_vision_model,
        "Clasifică acest screenshot/poză conform schemei. E o factură/chitanță de "
        "plătit? Conține o informație acționabilă (întâlnire, termen, memento)? "
        "Sau e irelevant (fără nicio informație utilă)? Răspunde STRICT conform schemei JSON date.",
        _imagine_pentru_vision(image_bytes, mime_type),
        ScreenshotClassification,
    )
    return ScreenshotClassification.model_validate_json(raw_json)


_CREATE_INVOICE_TOOL = {
    "type": "function",
    "function": {
        "name": "create_invoice",
        "description": (
            "Emite o factură nouă către un client. Apelează acest tool DOAR când "
            "utilizatorul cere explicit emiterea/generarea unei facturi (ex: 'emite o "
            "factură pentru Firma X, 1500 RON, pentru consultanță, scadentă vineri'). "
            "Pentru orice altă întrebare (raportare, situație facturi, taxe), NU apela "
            "tool-ul — răspunde direct cu text."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "client_name": {"type": "string", "description": "Numele clientului facturat"},
                "amount": {"type": "number", "description": "Suma totală de facturat, în RON"},
                "description": {
                    "type": "string",
                    "description": "Descrierea serviciilor sau produselor facturate",
                },
                "due_date": {
                    "type": "string",
                    "description": (
                        "Data scadenței facturii, format YYYY-MM-DD, calculată relativ "
                        "la data de referință dacă userul spune 'vineri', 'în 10 zile' etc."
                    ),
                },
            },
            "required": ["client_name", "amount", "description", "due_date"],
        },
    },
}


async def chat_financiar_copilot(
    session: AsyncSession, tenant_id: str, intrebare: str
) -> tuple[str | None, dict | None]:
    """Echivalentul local al services.ai.chat_financiar_copilot — tool-calling prin
    Ollama (qwen2.5:7b-instruct suportă nativ apeluri de funcții)."""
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
    response = await client.chat(
        model=settings.ollama_text_model,
        messages=[{"role": "user", "content": prompt}],
        tools=[_CREATE_INVOICE_TOOL],
    )

    tool_calls = response.message.tool_calls
    if tool_calls:
        apel = tool_calls[0]
        return None, {"name": apel.function.name, "args": dict(apel.function.arguments)}

    return (response.message.content or "").strip(), None
