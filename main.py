"""
Punctul de intrare al aplicației Plăți AI.
"""
import asyncio
import json
import logging
import tempfile
import time
import urllib.parse
import uuid
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

from fastapi import (
    BackgroundTasks,
    Depends,
    FastAPI,
    File,
    Form,
    HTTPException,
    Query,
    Request,
    Response,
    UploadFile,
)
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import IntegrityError
from starlette.datastructures import UploadFile as StarletteUploadFile
from pydantic import BaseModel
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from config import settings
from database import async_session_factory, get_session, init_db
from models import (
    BankAccount,
    BankConnection,
    BankTransaction,
    CashLedger,
    DebugRequestLog,
    Invoice,
    MonitoredCompany,
    Payment,
    PrioritateTask,
    StatusConexiuneBancara,
    StatusPlata,
    StatusPlataPIS,
    StatusTask,
    Task,
    Tenant,
    TenantSettings,
    TipFactura,
    TipFirmaMonitorizata,
    TipMiscareCasa,
    User,
)
from schemas import ComandaCasa, CreateInvoiceRequest, InvoiceExtractionSchema, TipContinutScreenshot
from scheduler import start_scheduler
from services.anaf_client import AnafClient, CompanyProfile, FinancialYear, TreasuryIban
from services.log_buffer import log_buffer_handler
from services.ai import (
    MIME_TYPES_ACCEPTATE,
    chat_financiar_copilot,
    clasifica_screenshot,
    extraie_factura,
    extrage_comanda_casa,
    extrage_task_din_imagine,
    extrage_task_din_text,
    raspunde_intrebare_financiara,
)
from services.auth import creeaza_token, decodeaza_token, hash_parola, verifica_parola
from services.cash_ledger import calculeaza_sold_casa, proceseaza_comanda_casa
from services.crypto import decrypt
from services.fiscal import (
    CalendarAnalytics,
    CheltuialaCategorie,
    SimulareOptimizareFiscala,
    calculeaza_analytics,
    calculeaza_cheltuieli_pe_categorie,
    simuleaza_optimizare_fiscala,
)
from services.oblio import OblioClient
from services.qr import genereaza_qr_factura
from services.resend_client import ResendClient
from services.saga_export import genereaza_xml_export
from services.saltedge_client import MAPARE_STATUS_PLATA, SaltEdgeApiError, SaltEdgeClient
from services.stripe_client import creeaza_checkout_session, genereaza_factura_saas_html, genereaza_link_plata
from services.twilio_client import descarca_media_twilio, trimite_whatsapp_twilio
from services.whatsapp import WhatsAppClient
from services.whisper_service import load_whisper_model, transcribe_audio

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("plati_ai")

# Log Viewer din /dev-admin — captează tot ce trece prin logging (orice logger, orice
# modul), nu doar "plati_ai", ca să vedem și erorile Whisper/CORS/etc.
logging.getLogger().addHandler(log_buffer_handler)

EXTENSII_AUDIO_ACCEPTATE = {".ogg", ".mp4", ".m4a"}


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    start_scheduler()

    logger.info("Preîncarc modelul Whisper (poate dura la prima pornire — descarcă modelul)...")
    app.state.whisper = await asyncio.to_thread(load_whisper_model)
    logger.info("Whisper e cald și gata de folosit (latență zero pe primul request vocal).")

    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)

# GUI-ul (Vite, localhost:5173 în dev) rulează pe alt port decât backend-ul —
# fără CORS, browserul blochează apelurile fetch/axios către /api/v1/*.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health() -> dict:
    return {
        "status": "ok",
        "environment": settings.environment,
        "oblio_mock": settings.oblio_mock,
        "whatsapp_mock": settings.whatsapp_mock,
    }


@app.get("/tenants")
async def listeaza_tenanti(session: AsyncSession = Depends(get_session)) -> list[Tenant]:
    """Endpoint utilitar — găsește rapid tenant_id-ul de folosit în /docs în timpul demo-ului."""
    result = await session.execute(select(Tenant))
    return result.scalars().all()


@app.get("/tenants/{tenant_id}/invoices")
async def listeaza_facturi(tenant_id: str, session: AsyncSession = Depends(get_session)) -> list[Invoice]:
    """Endpoint utilitar pentru verificarea rapidă a rezultatelor în timpul testării."""
    result = await session.execute(select(Invoice).where(Invoice.tenant_id == tenant_id))
    return result.scalars().all()


# ---------------------------------------------------------------------------
# INDEXARE MANUALĂ A FACTURILOR (fără WhatsApp — pentru demo live / testare locală)
# ---------------------------------------------------------------------------

@app.post("/tenants/{tenant_id}/invoices/upload")
async def indexeaza_factura_din_fisier(
    tenant_id: str,
    file: UploadFile = File(..., description="Factură ca PDF, PNG, JPEG sau WEBP"),
    session: AsyncSession = Depends(get_session),
) -> Invoice:
    """Indexare manuală: încarci o factură (poză sau PDF) direct din /docs sau din orice
    client HTTP, iar Gemini o extrage și o înregistrează în Oblio — exact ca pe fluxul de
    WhatsApp, dar declanșat manual, fără să ai nevoie de un cont Meta Business live.
    """
    tenant, tenant_settings = await _obtine_tenant(session, tenant_id)

    mime_type = file.content_type or "application/octet-stream"
    if mime_type not in MIME_TYPES_ACCEPTATE:
        raise HTTPException(
            status_code=415,
            detail=f"Tip de fișier neacceptat: {mime_type}. Folosește PDF, PNG, JPEG sau WEBP.",
        )

    file_bytes = await file.read()
    date_extrase = await extraie_factura(file_bytes, mime_type)

    try:
        return await _creeaza_si_inregistreaza_factura(session, tenant, tenant_settings, date_extrase)
    except DuplicateInvoiceError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@app.post("/tenants/{tenant_id}/invoices/manual")
async def indexeaza_factura_manual(
    tenant_id: str,
    date_factura: InvoiceExtractionSchema,
    session: AsyncSession = Depends(get_session),
) -> Invoice:
    """Indexare 100% manuală: introduci direct câmpurile facturii (fără fișier, fără Gemini)
    — utilă în demo când nu ai o factură reală la îndemână.
    """
    tenant, tenant_settings = await _obtine_tenant(session, tenant_id)
    try:
        return await _creeaza_si_inregistreaza_factura(session, tenant, tenant_settings, date_factura)
    except DuplicateInvoiceError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


async def _obtine_tenant(
    session: AsyncSession, tenant_id: str
) -> tuple[Tenant, TenantSettings]:
    result = await session.execute(
        select(Tenant, TenantSettings)
        .join(TenantSettings, TenantSettings.tenant_id == Tenant.id)
        .where(Tenant.id == tenant_id)
    )
    row = result.first()
    if row is None:
        raise HTTPException(status_code=404, detail="Tenant inexistent sau fără TenantSettings configurate.")
    return row[0], row[1]


async def _tenant_implicit(session: AsyncSession) -> tuple[Tenant, TenantSettings]:
    """Endpoint-urile personale /api/v1/* (rulate local, un singur user) nu cer tenant_id
    explicit — folosesc primul (și, în acest MVP local, singurul) tenant din DB."""
    result = await session.execute(
        select(Tenant, TenantSettings).join(TenantSettings, TenantSettings.tenant_id == Tenant.id)
    )
    row = result.first()
    if row is None:
        raise HTTPException(
            status_code=404,
            detail="Niciun tenant configurat. Rulează scripts/seed_tenant.py mai întâi.",
        )
    return row[0], row[1]


# ---------------------------------------------------------------------------
# API v1 — extracție facturi cu QR, task-uri fricțiune-zero (voce/vision), chat, fiscal
# ---------------------------------------------------------------------------

@app.post("/api/v1/extract-invoice")
async def extract_invoice(
    file: UploadFile = File(..., description="Factură ca PDF (sau imagine — PNG/JPEG/WEBP)"),
    session: AsyncSession = Depends(get_session),
) -> Invoice:
    """Extrage o factură cu Gemini, generează automat QR-ul EPC de plată (SEPA credit
    transfer) și salvează totul — inclusiv QR-ul — în DB."""
    tenant, tenant_settings = await _tenant_implicit(session)

    mime_type = file.content_type or "application/pdf"
    if mime_type not in MIME_TYPES_ACCEPTATE:
        raise HTTPException(
            status_code=415,
            detail=f"Tip de fișier neacceptat: {mime_type}. Folosește PDF, PNG, JPEG sau WEBP.",
        )

    file_bytes = await file.read()
    date_extrase = await extraie_factura(file_bytes, mime_type)
    invoice = await _creeaza_si_inregistreaza_factura(session, tenant, tenant_settings, date_extrase)

    if invoice.iban_furnizor:
        invoice.qr_code_base64 = genereaza_qr_factura(
            nume_furnizor=invoice.nume_furnizor,
            iban_furnizor=invoice.iban_furnizor,
            suma_totala=invoice.suma_totala,
            numar_factura=invoice.numar_factura,
            moneda=invoice.moneda,
        )
        session.add(invoice)
        await session.commit()
        await session.refresh(invoice)
    else:
        logger.warning(
            "Factura %s nu are IBAN furnizor extras — QR de plată omis.", invoice.numar_factura
        )

    return invoice


@app.post("/api/v1/voice-task")
async def voice_task(
    file: UploadFile = File(..., description="Mesaj vocal: .ogg, .mp4 sau .m4a"),
    session: AsyncSession = Depends(get_session),
) -> Task:
    """Fricțiune zero: trimiți o notă vocală de pe mobil, ea devine task în DB.
    Transcriere locală (faster-whisper, preîncărcat, latență zero) + mapare
    structurată prin Gemini, cu date relative calculate corect (azi = data reală)."""
    tenant, _tenant_settings = await _tenant_implicit(session)

    extensie = Path(file.filename or "audio.ogg").suffix.lower() or ".ogg"
    if extensie not in EXTENSII_AUDIO_ACCEPTATE:
        raise HTTPException(status_code=415, detail=f"Format audio neacceptat: {extensie}")

    temp_path = Path(tempfile.gettempdir()) / f"plati-ai-voice-{uuid.uuid4().hex}{extensie}"
    audio_bytes = await file.read()
    await asyncio.to_thread(temp_path.write_bytes, audio_bytes)

    try:
        text_transcris = await asyncio.to_thread(
            transcribe_audio, app.state.whisper, str(temp_path), "ro", 5
        )
    finally:
        temp_path.unlink(missing_ok=True)

    if not text_transcris:
        raise HTTPException(status_code=422, detail="Nu am putut transcrie niciun text din mesajul vocal.")

    date_task = await extrage_task_din_text(text_transcris)

    task = Task(
        tenant_id=tenant.id,
        titlu_task=date_task.titlu_task,
        context_detaliat=date_task.context_detaliat,
        data_limita=date_task.data_limita,
        ora_limita=date_task.ora_limita,
        prioritate=PrioritateTask(date_task.prioritate.value),
        sursa="voce",
    )
    session.add(task)
    await session.commit()
    await session.refresh(task)
    return task


@app.post("/api/v1/vision-task")
async def vision_task(
    file: UploadFile = File(..., description="Screenshot: SMS bancar, notificare sau email"),
    session: AsyncSession = Depends(get_session),
) -> Task:
    """1-Tap din Shortcut-ul iOS (Back Tap): screenshot -> Gemini Vision -> task în DB.
    Identifică automat contextul (SMS bancar, notificare push, email) din imagine."""
    tenant, _tenant_settings = await _tenant_implicit(session)

    mime_type = file.content_type or "image/png"
    tipuri_imagine = MIME_TYPES_ACCEPTATE - {"application/pdf"}
    if mime_type not in tipuri_imagine:
        raise HTTPException(status_code=415, detail=f"Tip de imagine neacceptat: {mime_type}.")

    image_bytes = await file.read()
    date_task = await extrage_task_din_imagine(image_bytes, mime_type)

    task = Task(
        tenant_id=tenant.id,
        titlu_task=date_task.titlu_task,
        context_detaliat=date_task.context_detaliat,
        data_limita=date_task.data_limita,
        ora_limita=date_task.ora_limita,
        prioritate=PrioritateTask(date_task.prioritate.value),
        sursa="screenshot",
    )
    session.add(task)
    await session.commit()
    await session.refresh(task)
    return task


async def _proceseaza_smart_screenshot_bg(
    tenant_id: uuid.UUID, image_bytes: bytes, mime_type: str, nume_fisier: str
) -> None:
    """Rulează DUPĂ ce răspunsul a fost deja trimis către client (FastAPI BackgroundTasks).
    Deschide propria sesiune DB — cea din request se închide imediat ce răspunsul pleacă,
    nu poate fi refolosită aici. Necesar pentru că Shortcuts iOS are un timeout de conexiune
    mult mai mic decât durata reală a 1-2 apeluri Gemini secvențiale (poate depăși 60-90s
    când modelul e încărcat) — dacă am aștepta sincron, clientul renunță la conexiune
    înainte să apucăm să salvăm rezultatul sau jurnalul de debug."""
    inceput = time.monotonic()
    tip_detectat = "necunoscut"
    mesaj_confirmare = ""
    eroare: str | None = None

    async with async_session_factory() as session:
        tenant = await session.get(Tenant, tenant_id)
        tenant_settings = (
            await session.execute(
                select(TenantSettings).where(TenantSettings.tenant_id == tenant_id)
            )
        ).scalar_one()

        try:
            clasificare = await clasifica_screenshot(image_bytes, mime_type)
            tip_detectat = clasificare.tip.value

            if clasificare.tip == TipContinutScreenshot.FACTURA:
                date_extrase = await extraie_factura(image_bytes, mime_type)
                invoice = await _creeaza_si_inregistreaza_factura(
                    session, tenant, tenant_settings, date_extrase
                )

                if invoice.iban_furnizor:
                    invoice.qr_code_base64 = genereaza_qr_factura(
                        nume_furnizor=invoice.nume_furnizor,
                        iban_furnizor=invoice.iban_furnizor,
                        suma_totala=invoice.suma_totala,
                        numar_factura=invoice.numar_factura,
                        moneda=invoice.moneda,
                    )
                    session.add(invoice)
                    await session.commit()

                mesaj_confirmare = (
                    f"Factură salvată: {invoice.nume_furnizor} — {invoice.suma_totala} {invoice.moneda}."
                )

            elif clasificare.tip == TipContinutScreenshot.TASK:
                date_task = await extrage_task_din_imagine(image_bytes, mime_type)
                task = Task(
                    tenant_id=tenant.id,
                    titlu_task=date_task.titlu_task,
                    context_detaliat=date_task.context_detaliat,
                    data_limita=date_task.data_limita,
                    ora_limita=date_task.ora_limita,
                    prioritate=PrioritateTask(date_task.prioritate.value),
                    sursa="screenshot",
                )
                session.add(task)
                await session.commit()

                mesaj_confirmare = f"Task salvat: {task.titlu_task} — scadent {task.data_limita}."

            else:
                mesaj_confirmare = "Poza nu conține nicio informație acționabilă — nu am salvat nimic."

        except Exception as exc:
            logger.exception("Eroare la procesarea în fundal a /api/v1/smart-screenshot")
            eroare = str(exc)
            mesaj_confirmare = "❌ Am întâmpinat o eroare la procesarea pozei."

        session.add(
            DebugRequestLog(
                sursa="iphone_shortcut",
                from_number=nume_fisier,
                media_content_type=mime_type,
                num_media=1,
                tip_detectat=tip_detectat,
                succes=eroare is None,
                mesaj_confirmare=mesaj_confirmare,
                eroare=eroare,
                durata_ms=int((time.monotonic() - inceput) * 1000),
            )
        )
        await session.commit()


@app.post("/api/v1/smart-screenshot")
async def smart_screenshot(
    request: Request,
    background_tasks: BackgroundTasks,
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Endpoint unic pentru Shortcut-ul iOS (Back Tap / Share Sheet): userul face poză la
    orice — o factură, un mesaj cu o întâlnire, sau ceva trimis din greșeală — fără să
    aleagă tipul. Gemini Vision clasifică întâi conținutul, apoi rutează automat:
    factură -> extragere + QR, task -> extragere task, irelevant -> ignorat.

    Nu leagă parsarea de un nume fix de câmp ("file") — clientul iOS Shortcuts trimite
    uneori câmpul fără nume (name=""), deci luăm primul fișier găsit în form-data,
    indiferent de cheie, ca să nu depindem de particularități ale UI-ului Shortcuts.

    Acceptă și cazul în care Shortcuts trimite poza ca BODY BRUT (Content-Type:
    image/png sau image/jpeg direct, fără multipart/form-data) — comportamentul
    implicit al acțiunii "Get Contents of URL" cu Request Body = File. `request.form()`
    nu găsește nimic într-un body raw, deci verificăm întâi Content-Type-ul request-ului
    înainte de a încerca parsarea ca form-data.

    Răspunde INSTANT (doar validare + citire fișier), iar clasificarea/extragerea cu
    Gemini rulează în fundal (BackgroundTasks) — Shortcuts iOS are un timeout de conexiune
    mai mic decât durata posibilă a apelurilor Gemini, deci nu putem ține clientul în
    așteptare. Rezultatul apare pe Facturi/Task-uri, iar tot procesul e vizibil integral
    (succes sau eroare) pe pagina „Debug" din GUI.
    """
    tenant, _tenant_settings = await _tenant_implicit(session)

    tipuri_imagine = MIME_TYPES_ACCEPTATE - {"application/pdf"}
    content_type_request = (request.headers.get("content-type") or "").split(";")[0].strip()

    if content_type_request in tipuri_imagine:
        # Body brut (nu multipart) — cazul Shortcuts "Request Body: File".
        mime_type = content_type_request
        nume_fisier = "screenshot.png"
        image_bytes = await request.body()
    else:
        form = await request.form()
        file = next((v for v in form.values() if isinstance(v, StarletteUploadFile)), None)
        if file is None:
            raise HTTPException(
                status_code=422,
                detail="Niciun fișier găsit în request — trimite poza ca form-data (orice nume de câmp) sau ca body brut de imagine.",
            )

        mime_type = file.content_type or "image/png"
        nume_fisier = file.filename or "screenshot.png"
        if mime_type not in tipuri_imagine:
            raise HTTPException(status_code=415, detail=f"Tip de imagine neacceptat: {mime_type}.")

        image_bytes = await file.read()

    if not image_bytes:
        raise HTTPException(status_code=422, detail="Fișierul primit este gol.")

    background_tasks.add_task(
        _proceseaza_smart_screenshot_bg, tenant.id, image_bytes, mime_type, nume_fisier
    )

    return {
        "status": "primit",
        "mesaj": "Poza a fost primită și se procesează — verifică pagina Debug în câteva secunde.",
    }


@app.get("/api/v1/invoices")
async def listeaza_facturi_v1(session: AsyncSession = Depends(get_session)) -> list[Invoice]:
    """Listă facturi pentru tenant-ul implicit — sursă pentru polling live (2s) din GUI."""
    tenant, _tenant_settings = await _tenant_implicit(session)
    result = await session.execute(
        select(Invoice).where(Invoice.tenant_id == tenant.id).order_by(Invoice.creat_la.desc())
    )
    return result.scalars().all()


@app.get("/api/v1/invoices/{invoice_id}/reminder-link")
async def genereaza_link_recuperare_creanta(
    invoice_id: str, session: AsyncSession = Depends(get_session)
) -> dict:
    """Recuperare creanțe 1-Tap: generează un link wa.me precompletat cu un mesaj ferm
    de reamintire (sumă exactă + IBAN de încasare), gata de trimis către client cu un
    singur click din GUI. Nu trimite nimic automat — deschide doar WhatsApp cu textul
    pregătit, userul apasă Send el însuși (evită problema Twilio Sandbox, care nu poate
    trimite programatic către numere care nu s-au alăturat sandbox-ului)."""
    invoice = await session.get(Invoice, invoice_id)
    if invoice is None or invoice.tip_factura != TipFactura.EMISA:
        raise HTTPException(status_code=404, detail="Factură emisă inexistentă.")
    if not invoice.telefon_client:
        raise HTTPException(
            status_code=422, detail="Factura nu are un număr de telefon salvat pentru client."
        )

    scadenta = f" (scadentă {invoice.data_scadenta.strftime('%d.%m.%Y')})" if invoice.data_scadenta else ""
    mesaj = (
        f"Bună ziua, vă contactez referitor la factura {invoice.numar_factura}{scadenta}, "
        f"în valoare de {invoice.suma_totala:.2f} {invoice.moneda}, care rămâne neîncasată. "
        f"Vă rugăm să efectuați plata cât mai curând. IBAN: {invoice.iban_furnizor or 'N/A'}. "
        "Mulțumim!"
    )

    numar_curatat = "".join(ch for ch in invoice.telefon_client if ch.isdigit())
    link = f"https://wa.me/{numar_curatat}?text={urllib.parse.quote(mesaj)}"
    return {"link": link, "mesaj": mesaj}


class SetareDeductibilitate(BaseModel):
    pct: int  # 50 sau 100


@app.patch("/api/v1/invoices/{invoice_id}/deductibility")
async def seteaza_deductibilitate(
    invoice_id: str, payload: SetareDeductibilitate, session: AsyncSession = Depends(get_session)
) -> Invoice:
    """Confirmă direct din GUI procentul de deductibilitate al unei cheltuieli (50% sau
    100%) — echivalentul răspunsului „50”/„100” pe WhatsApp (vezi _rezolva_deductibilitate_pendinte),
    dar declanșat cu un click din tabelul de facturi, fără să treci prin WhatsApp."""
    if payload.pct not in (50, 100):
        raise HTTPException(status_code=422, detail="Procentul de deductibilitate trebuie să fie 50 sau 100.")
    invoice = await session.get(Invoice, invoice_id)
    if invoice is None:
        raise HTTPException(status_code=404, detail="Factură inexistentă.")
    invoice.deductibility_pct = payload.pct
    session.add(invoice)
    await session.commit()
    await session.refresh(invoice)
    return invoice


@app.get("/api/v1/debug/logs")
async def listeaza_debug_logs(
    limit: int = 50, session: AsyncSession = Depends(get_session)
) -> list[DebugRequestLog]:
    """Jurnalul brut al tuturor request-urilor de ingestie primite din orice canal —
    WhatsApp (Twilio) și Shortcut-ul iOS (/api/v1/smart-screenshot etc.) — pentru pagina
    „Debug" din GUI. Nu e scopat pe tenant (e diagnostic, nu date de business), doar cele
    mai recente `limit` intrări."""
    result = await session.execute(
        select(DebugRequestLog).order_by(DebugRequestLog.primit_la.desc()).limit(limit)
    )
    return result.scalars().all()


@app.get("/api/v1/tasks")
async def listeaza_tasks(session: AsyncSession = Depends(get_session)) -> list[Task]:
    """Listă task-uri pentru tenant-ul implicit (voce, screenshot, text WhatsApp) —
    sursă pentru polling live (2s) din pagina „Task-uri" a GUI-ului."""
    tenant, _tenant_settings = await _tenant_implicit(session)
    result = await session.execute(
        select(Task).where(Task.tenant_id == tenant.id).order_by(Task.data_limita.asc())
    )
    return result.scalars().all()


@app.patch("/api/v1/tasks/{task_id}/toggle")
async def toggle_task(task_id: str, session: AsyncSession = Depends(get_session)) -> Task:
    """Comută un task între Activ și Finalizat — folosit de checkbox-ul din GUI."""
    task = await session.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task inexistent.")
    task.status_task = (
        StatusTask.FINALIZAT if task.status_task == StatusTask.ACTIV else StatusTask.ACTIV
    )
    session.add(task)
    await session.commit()
    await session.refresh(task)
    return task


@app.post("/api/v1/create-invoice")
async def create_invoice(
    payload: CreateInvoiceRequest, session: AsyncSession = Depends(get_session)
) -> Invoice:
    """Invoice Factory — emitere manuală (din formularul Shadcn) a unei facturi noi către
    un client. Exact același pipeline ca extract-invoice: calcul, QR EPC, salvare DB —
    diferă doar sursa datelor (JSON direct, nu Gemini/PDF)."""
    tenant, tenant_settings = await _tenant_implicit(session)
    return await _creeaza_factura_emisa(session, tenant, tenant_settings, payload)


async def _creeaza_factura_emisa(
    session: AsyncSession,
    tenant: Tenant,
    tenant_settings: TenantSettings,
    payload: CreateInvoiceRequest,
) -> Invoice:
    numar_existente = (
        await session.execute(
            select(Invoice).where(
                Invoice.tenant_id == tenant.id, Invoice.tip_factura == TipFactura.EMISA
            )
        )
    ).scalars().all()
    numar_factura = f"FE-{date.today().year}-{len(numar_existente) + 1:04d}"

    invoice = Invoice(
        tenant_id=tenant.id,
        tip_factura=TipFactura.EMISA,
        # La facturile EMISE, "furnizorul" de pe QR suntem NOI (beneficiarul plății) —
        # exact ca la facturile primite, unde furnizorul e cel căruia îi plătim.
        nume_furnizor=tenant.nume_firma,
        cui_furnizor=tenant.cui,
        iban_furnizor=tenant_settings.iban_incasare,
        nume_client=payload.client_name,
        telefon_client=payload.client_phone,
        descriere=payload.description,
        numar_factura=numar_factura,
        suma_totala=payload.amount,
        data_emitere=date.today(),
        data_scadenta=payload.due_date,
        status_plata=StatusPlata.NEPLATIT,
    )
    session.add(invoice)
    await session.commit()
    await session.refresh(invoice)

    if invoice.iban_furnizor:
        invoice.qr_code_base64 = genereaza_qr_factura(
            nume_furnizor=invoice.nume_furnizor,
            iban_furnizor=invoice.iban_furnizor,
            suma_totala=invoice.suma_totala,
            numar_factura=invoice.numar_factura,
            moneda=invoice.moneda,
        )
        session.add(invoice)
        await session.commit()
        await session.refresh(invoice)

    return invoice


class SoldCurentRequest(BaseModel):
    sold_curent_ron: float


@app.patch("/api/v1/settings/sold-curent")
async def actualizeaza_sold_curent(
    payload: SoldCurentRequest, session: AsyncSession = Depends(get_session)
) -> TenantSettings:
    """Actualizează soldul curent estimat — punctul de plecare pentru radarul de
    cashflow predictiv (services/fiscal.py:calculeaza_runway). Editabil inline direct
    din cardul „Radar Cashflow” de pe pagina Cashflow Calendar."""
    _tenant, tenant_settings = await _tenant_implicit(session)
    tenant_settings.sold_curent_ron = payload.sold_curent_ron
    session.add(tenant_settings)
    await session.commit()
    await session.refresh(tenant_settings)
    return tenant_settings


class EmailContabilaRequest(BaseModel):
    email_contabila: str


@app.patch("/api/v1/settings/email-contabila")
async def actualizeaza_email_contabila(
    payload: EmailContabilaRequest, session: AsyncSession = Depends(get_session)
) -> TenantSettings:
    """Salvează email-ul contabilei — destinația implicită a exportului lunar automat
    (POST /api/v1/export/email, via Resend)."""
    _tenant, tenant_settings = await _tenant_implicit(session)
    tenant_settings.email_contabila = payload.email_contabila
    session.add(tenant_settings)
    await session.commit()
    await session.refresh(tenant_settings)
    return tenant_settings


class ExportEmailRequest(BaseModel):
    email_destinatar: str | None = None


def _construieste_html_export(invoices: list[Invoice]) -> str:
    randuri = "".join(
        f"<tr><td>{inv.numar_factura}</td><td>{inv.nume_furnizor if inv.tip_factura == TipFactura.PRIMITA else inv.nume_client}</td>"
        f"<td>{inv.data_emitere}</td><td>{inv.suma_totala:.2f} {inv.moneda}</td>"
        f"<td>{inv.status_plata.value}</td><td>{inv.categorie_cheltuiala or '—'}</td></tr>"
        for inv in invoices
    )
    total = sum(inv.suma_totala for inv in invoices)
    return f"""
    <h2>Export facturi — Plăți AI</h2>
    <p>{len(invoices)} facturi, total {total:.2f} RON.</p>
    <table border="1" cellpadding="6" cellspacing="0" style="border-collapse:collapse;font-family:sans-serif;font-size:13px">
        <thead><tr><th>Nr. factură</th><th>Furnizor/Client</th><th>Data</th><th>Sumă</th><th>Status</th><th>Categorie</th></tr></thead>
        <tbody>{randuri}</tbody>
    </table>
    """


@app.post("/api/v1/export/email")
async def exporta_facturi_pe_email(
    payload: ExportEmailRequest, session: AsyncSession = Depends(get_session)
) -> dict:
    """Export automat pe mail (Resend): trimite toate facturile lunii curente direct
    în inbox-ul contabilei, fără să mai treacă manual prin fiecare document."""
    tenant, tenant_settings = await _tenant_implicit(session)
    destinatar = payload.email_destinatar or tenant_settings.email_contabila
    if not destinatar:
        raise HTTPException(
            status_code=422,
            detail="Nu există niciun email de contabilă salvat — completează-l sau trimite unul explicit.",
        )

    inceput_luna = date.today().replace(day=1)
    result = await session.execute(
        select(Invoice).where(Invoice.tenant_id == tenant.id, Invoice.data_emitere >= inceput_luna)
    )
    invoices = list(result.scalars().all())

    html = _construieste_html_export(invoices)
    resend = ResendClient()
    raspuns = await resend.trimite_export_facturi(
        destinatar, f"Export facturi Plăți AI — {date.today().strftime('%B %Y')}", html
    )
    return {"trimis_catre": destinatar, "numar_facturi": len(invoices), "mock": raspuns.get("mock", False)}


@app.get("/api/v1/export/saga")
async def exporta_saga(session: AsyncSession = Depends(get_session)) -> Response:
    """„Troianul Contabil" — export XML generic al facturilor lunii curente, cu
    denumiri de câmpuri uzuale în contabilitatea românească. Vezi disclaimer-ul din
    services/saga_export.py: formatul exact acceptat de SAGA diferă per instalare —
    ăsta e un punct de plecare, nu o garanție de compatibilitate directă."""
    tenant, _tenant_settings = await _tenant_implicit(session)
    inceput_luna = date.today().replace(day=1)
    result = await session.execute(
        select(Invoice).where(Invoice.tenant_id == tenant.id, Invoice.data_emitere >= inceput_luna)
    )
    invoices = list(result.scalars().all())

    xml_bytes = genereaza_xml_export(invoices, date.today())
    nume_fisier = f"export-facturi-{date.today().strftime('%Y-%m')}.xml"
    return Response(
        content=xml_bytes,
        media_type="application/xml",
        headers={"Content-Disposition": f'attachment; filename="{nume_fisier}"'},
    )


@app.get("/api/v1/fiscal/simulate")
async def simuleaza_fiscal(
    suma_achizitie_ron: float = Query(..., ge=0),
    session: AsyncSession = Depends(get_session),
) -> SimulareOptimizareFiscala:
    """Simulator optimizare fiscală: arată în timp real cum o achiziție deductibilă
    ipotetică reduce impozitul pe dividende — folosit de widget-ul din Cashflow
    Calendar (slider/input pentru suma de simulat)."""
    _tenant, tenant_settings = await _tenant_implicit(session)
    return await simuleaza_optimizare_fiscala(session, tenant_settings, suma_achizitie_ron)


@app.get("/api/v1/expenses/by-category")
async def cheltuieli_pe_categorie(session: AsyncSession = Depends(get_session)) -> list[CheltuialaCategorie]:
    """Widget dashboard: cât s-a cheltuit pe fiecare categorie (combustibil, protocol,
    birotică etc.) în ultimele 30 de zile — categoria e dedusă automat de AI la
    extragerea fiecărei facturi primite, fără triaj manual."""
    tenant, _tenant_settings = await _tenant_implicit(session)
    return await calculeaza_cheltuieli_pe_categorie(session, tenant.id)


# ---------------------------------------------------------------------------
# MANAGEMENT FIRME — onboarding CUI, „Stalker Fiscal" (comparație competitori),
# generator IBAN trezorerie. Sursa de date: services/anaf_client.py (mock implicit,
# ANAF_MOCK=False + ANAF_BASE_URL pentru acces real — vezi disclaimer-ul din fișier).
# ---------------------------------------------------------------------------

def _companie_din_profil(
    tenant_id: uuid.UUID, profil: CompanyProfile, tip: TipFirmaMonitorizata
) -> MonitoredCompany:
    return MonitoredCompany(
        tenant_id=tenant_id,
        cui=profil.cui,
        denumire=profil.denumire,
        nr_reg_com=profil.nr_reg_com,
        adresa=profil.adresa,
        cod_caen=profil.cod_caen,
        descriere_caen=profil.descriere_caen,
        stare=profil.stare,
        platitor_tva=profil.platitor_tva,
        tip=tip,
    )


class OnboardCuiRequest(BaseModel):
    cui: str


@app.post("/api/v1/companies/onboard")
async def onboard_firma(
    payload: OnboardCuiRequest, session: AsyncSession = Depends(get_session)
) -> MonitoredCompany:
    """Onboarding cu fricțiune zero: userul introduce doar CUI-ul, tragem restul
    (denumire, adresă, CAEN, stare ONRC) de la ANAF și salvăm profilul PROPRIU al
    firmei. Dacă profilul propriu există deja, îl actualizăm (upsert)."""
    tenant, _tenant_settings = await _tenant_implicit(session)
    anaf = AnafClient()
    profil = await anaf.obtine_firma(payload.cui)

    existent = (
        await session.execute(
            select(MonitoredCompany).where(
                MonitoredCompany.tenant_id == tenant.id,
                MonitoredCompany.tip == TipFirmaMonitorizata.PROFIL_PROPRIU,
            )
        )
    ).scalars().first()

    if existent:
        for camp, valoare in _companie_din_profil(tenant.id, profil, TipFirmaMonitorizata.PROFIL_PROPRIU).model_dump(
            exclude={"id", "tenant_id", "creat_la", "date_financiare_json"}
        ).items():
            setattr(existent, camp, valoare)
        companie = existent
    else:
        companie = _companie_din_profil(tenant.id, profil, TipFirmaMonitorizata.PROFIL_PROPRIU)

    session.add(companie)
    await session.commit()
    await session.refresh(companie)
    return companie


@app.get("/api/v1/companies")
async def listeaza_companii(session: AsyncSession = Depends(get_session)) -> list[MonitoredCompany]:
    """Toate firmele monitorizate — profilul propriu + competitorii urmăriți."""
    tenant, _tenant_settings = await _tenant_implicit(session)
    result = await session.execute(
        select(MonitoredCompany)
        .where(MonitoredCompany.tenant_id == tenant.id)
        .order_by(MonitoredCompany.creat_la.desc())
    )
    return result.scalars().all()


@app.get("/api/v1/companies/search")
async def cauta_firme_endpoint(q: str = Query(..., min_length=2)) -> list[dict]:
    """„Stalker Fiscal" — bara de căutare: caută competitori după nume/CUI."""
    anaf = AnafClient()
    rezultate = await anaf.cauta_firme(q)
    return [r.model_dump() for r in rezultate]


class StalkCuiRequest(BaseModel):
    cui: str


@app.post("/api/v1/companies/stalk")
async def stalk_firma(
    payload: StalkCuiRequest, session: AsyncSession = Depends(get_session)
) -> dict:
    """Trage profilul + istoricul financiar pe 8 ani al unui competitor, salvează-l
    ca firmă monitorizată (tip=competitor) și întoarce datele gata de comparat cu
    firma proprie (grafic cinematic din GUI)."""
    tenant, _tenant_settings = await _tenant_implicit(session)
    anaf = AnafClient()
    profil = await anaf.obtine_firma(payload.cui)
    financiare = await anaf.obtine_financiare(payload.cui)

    companie = _companie_din_profil(tenant.id, profil, TipFirmaMonitorizata.COMPETITOR)
    companie.date_financiare_json = json.dumps([f.model_dump() for f in financiare])
    session.add(companie)
    await session.commit()
    await session.refresh(companie)

    return {"companie": companie.model_dump(), "financiare": [f.model_dump() for f in financiare]}


@app.get("/api/v1/companies/{company_id}/financials")
async def financiare_companie(
    company_id: str, session: AsyncSession = Depends(get_session)
) -> list[FinancialYear]:
    """Istoric financiar (cache local dacă există, altfel îl tragem live de la ANAF)."""
    companie = await session.get(MonitoredCompany, company_id)
    if companie is None:
        raise HTTPException(status_code=404, detail="Firmă inexistentă.")

    if companie.date_financiare_json:
        return [FinancialYear(**item) for item in json.loads(companie.date_financiare_json)]

    anaf = AnafClient()
    financiare = await anaf.obtine_financiare(companie.cui)
    companie.date_financiare_json = json.dumps([f.model_dump() for f in financiare])
    session.add(companie)
    await session.commit()
    return financiare


@app.get("/api/v1/companies/treasury-iban")
async def genereaza_iban_trezorerie(
    q: str = Query(..., description="Ex: 'TVA', 'impozit venit'"),
    treasury: str | None = Query(default=None, description="Cod trezorerie, opțional"),
) -> list[TreasuryIban]:
    """Generator IBAN Trezorerie: pe baza tipului de taxă (din calendarul fiscal),
    caută IBAN-ul corect de trezorerie — gata de copiat pentru plată prin BT Pay."""
    anaf = AnafClient()
    return await anaf.cauta_iban_trezorerie(q, treasury)


class ChatRequest(BaseModel):
    intrebare: str


@app.post("/api/v1/chat")
async def chat_copilot(payload: ChatRequest, session: AsyncSession = Depends(get_session)) -> dict:
    """AI Copilot Financiar — răspunde contextual pe baza tuturor facturilor și
    task-urilor din DB. Dacă userul cere emiterea unei facturi, Gemini apelează tool-ul
    `create_invoice` — îl executăm efectiv (salvare DB + QR) și confirmăm rezultatul."""
    tenant, tenant_settings = await _tenant_implicit(session)
    raspuns_text, tool_call = await chat_financiar_copilot(session, str(tenant.id), payload.intrebare)

    if tool_call and tool_call["name"] == "create_invoice":
        cerere = CreateInvoiceRequest(**tool_call["args"])
        invoice = await _creeaza_factura_emisa(session, tenant, tenant_settings, cerere)
        raspuns = (
            f"✅ Factură emisă cu succes: {invoice.nume_client} — "
            f"{invoice.suma_totala:.2f} {invoice.moneda}, scadentă {invoice.data_scadenta} "
            f"(factura {invoice.numar_factura})."
        )
    else:
        raspuns = raspuns_text or "Nu am putut genera un răspuns."

    return {"raspuns": raspuns}


@app.get("/api/v1/calendar/analytics")
async def calendar_analytics(session: AsyncSession = Depends(get_session)) -> CalendarAnalytics:
    """Calendarul obligațiilor fiscale Iulie-August 2026 + bilanț dividende T2 +
    monitorizare prag TVA 300.000 RON — vezi services/fiscal.py pentru reguli."""
    _tenant, tenant_settings = await _tenant_implicit(session)
    return await calculeaza_analytics(session, tenant_settings)


# ---------------------------------------------------------------------------
# WEBHOOK TWILIO (WhatsApp Sandbox) — mesaje REALE, de pe telefon
# ---------------------------------------------------------------------------

_MIME_TO_EXTENSIE_AUDIO = {
    "audio/ogg": ".ogg",
    "audio/opus": ".ogg",
    "audio/mpeg": ".mp3",
    "audio/mp4": ".m4a",
    "audio/x-m4a": ".m4a",
    "audio/amr": ".amr",
}


@dataclass
class RezultatProcesareTwilio:
    mesaj: str
    tip_detectat: str
    text_transcris: str | None = None


@app.post("/api/v1/twilio-webhook")
async def twilio_webhook(
    From: str = Form(...),
    Body: str | None = Form(None),
    NumMedia: int = Form(0),
    MediaUrl0: str | None = Form(None),
    MediaContentType0: str | None = Form(None),
    session: AsyncSession = Depends(get_session),
) -> Response:
    """Webhook master pentru Twilio WhatsApp Sandbox — primește mesaje REALE trimise de
    pe telefon (PDF, notă vocală sau text simplu) și le rutează automat spre fluxul
    potrivit, apoi confirmă rezultatul înapoi pe WhatsApp printr-un apel Twilio real.

    Fiecare request e logat integral în DebugRequestLog (payload brut + rezultat) —
    sursa de adevăr pentru pagina „Debug" din GUI.
    """
    numar_utilizator = From.removeprefix("whatsapp:")
    tenant, tenant_settings = await _tenant_implicit(session)

    inceput = time.monotonic()
    tip_detectat = "necunoscut"
    text_transcris: str | None = None
    eroare: str | None = None

    try:
        if NumMedia > 0 and MediaUrl0:
            rezultat = await _proceseaza_media_twilio(
                session, tenant, tenant_settings, MediaUrl0, MediaContentType0 or ""
            )
            mesaj_confirmare = rezultat.mesaj
            tip_detectat = rezultat.tip_detectat
            text_transcris = rezultat.text_transcris
        elif Body:
            rezultat = await _proceseaza_text_twilio(session, tenant, Body)
            mesaj_confirmare = rezultat.mesaj
            tip_detectat = rezultat.tip_detectat
        else:
            mesaj_confirmare = (
                "Nu am primit niciun conținut de procesat. Trimite o factură (PDF/poză), "
                "o notă vocală sau un mesaj text."
            )
            tip_detectat = "gol"
    except DuplicateInvoiceError as exc:
        mesaj_confirmare = f"⚠️ {exc}"
        tip_detectat = "duplicat"
        eroare = str(exc)
    except Exception as exc:
        logger.exception("Eroare la procesarea webhook-ului Twilio")
        mesaj_confirmare = "❌ Am întâmpinat o eroare la procesare. Încearcă din nou."
        eroare = str(exc)

    try:
        await trimite_whatsapp_twilio(numar_utilizator, mesaj_confirmare)
    except Exception:
        logger.exception("Nu am putut trimite confirmarea pe WhatsApp")
        eroare = eroare or "Confirmarea WhatsApp a eșuat (verifică credențialele Twilio în .env)."

    session.add(
        DebugRequestLog(
            sursa="twilio_whatsapp",
            from_number=numar_utilizator,
            body=Body,
            num_media=NumMedia,
            media_url=MediaUrl0,
            media_content_type=MediaContentType0,
            tip_detectat=tip_detectat,
            text_transcris=text_transcris,
            succes=eroare is None,
            mesaj_confirmare=mesaj_confirmare,
            eroare=eroare,
            durata_ms=int((time.monotonic() - inceput) * 1000),
        )
    )
    await session.commit()

    # Twilio se așteaptă la un răspuns TwiML valid (poate fi gol — confirmarea reală
    # se trimite deja separat, mai sus, prin apelul direct la Messages API).
    return Response(
        content='<?xml version="1.0" encoding="UTF-8"?><Response></Response>',
        media_type="application/xml",
    )


async def _proceseaza_media_twilio(
    session: AsyncSession,
    tenant: Tenant,
    tenant_settings: TenantSettings,
    media_url: str,
    content_type: str,
) -> RezultatProcesareTwilio:
    media_bytes = await descarca_media_twilio(media_url)

    if content_type == "application/pdf" or content_type.startswith("image/"):
        date_extrase = await extraie_factura(media_bytes, content_type)
        invoice = await _creeaza_si_inregistreaza_factura(
            session, tenant, tenant_settings, date_extrase, sursa_whatsapp_message_id="twilio-whatsapp"
        )

        if invoice.iban_furnizor:
            invoice.qr_code_base64 = genereaza_qr_factura(
                nume_furnizor=invoice.nume_furnizor,
                iban_furnizor=invoice.iban_furnizor,
                suma_totala=invoice.suma_totala,
                numar_factura=invoice.numar_factura,
                moneda=invoice.moneda,
            )
            session.add(invoice)
            await session.commit()

        tip = "factura_pdf" if content_type == "application/pdf" else "factura_imagine"
        return RezultatProcesareTwilio(
            mesaj=(
                f"✅ Șefu, am procesat și salvat factura de la {invoice.nume_furnizor} "
                f"({invoice.suma_totala} {invoice.moneda}) în baza de date!"
            ),
            tip_detectat=tip,
        )

    if content_type.startswith("audio/"):
        extensie = _MIME_TO_EXTENSIE_AUDIO.get(content_type, ".ogg")
        temp_path = Path(tempfile.gettempdir()) / f"plati-ai-twilio-{uuid.uuid4().hex}{extensie}"
        await asyncio.to_thread(temp_path.write_bytes, media_bytes)

        try:
            text_transcris = await asyncio.to_thread(
                transcribe_audio, app.state.whisper, str(temp_path), "ro", 5
            )
        finally:
            temp_path.unlink(missing_ok=True)

        if not text_transcris:
            return RezultatProcesareTwilio(
                mesaj="⚠️ Nu am putut înțelege nimic din mesajul vocal — mai încearcă o dată.",
                tip_detectat="voce",
            )

        task = await _salveaza_task_din_text(session, tenant, text_transcris, sursa="twilio_voce")
        return RezultatProcesareTwilio(
            mesaj=f"✅ Șefu, am notat task-ul: „{task.titlu_task}” pentru {task.data_limita}!",
            tip_detectat="voce",
            text_transcris=text_transcris,
        )

    return RezultatProcesareTwilio(
        mesaj=f"⚠️ Nu știu să procesez fișiere de tip {content_type or 'necunoscut'} încă.",
        tip_detectat="necunoscut",
    )


_CUVINTE_CASA = ("lei", "ron", "cash", "numerar", "casă", "casa", "încasat", "incasat", "plătit din", "platit din")


async def _proceseaza_text_twilio(
    session: AsyncSession, tenant: Tenant, body: str
) -> RezultatProcesareTwilio:
    text_normalizat = body.strip()

    # 1) Răspuns la o cerere de confirmare a deductibilității (ex: „50” sau „100”) —
    # se aplică ultimei facturi de tip combustibil aflate în așteptare pentru tenant.
    if text_normalizat in {"50", "100"}:
        rezultat = await _rezolva_deductibilitate_pendinte(session, tenant, int(text_normalizat))
        if rezultat is not None:
            return rezultat

    # 2) Comandă de Registru de Casă (mișcare de numerar) — detectată euristic din cuvinte
    # cheie, apoi parsată strict de Gemini.
    if any(cuvant in text_normalizat.lower() for cuvant in _CUVINTE_CASA):
        comanda = await extrage_comanda_casa(text_normalizat)
        rezultat_casa = await proceseaza_comanda_casa(
            session,
            tenant.id,
            comanda.suma_ron,
            TipMiscareCasa(comanda.tip.value),
            comanda.descriere,
            sursa="twilio_text",
        )
        return RezultatProcesareTwilio(mesaj=rezultat_casa.mesaj, tip_detectat="casa")

    # 3) Fallback implicit: orice alt text devine un task acționabil.
    task = await _salveaza_task_din_text(session, tenant, body, sursa="twilio_text")
    return RezultatProcesareTwilio(
        mesaj=f"✅ Șefu, am notat: „{task.titlu_task}” pentru {task.data_limita}!",
        tip_detectat="text",
    )


async def _rezolva_deductibilitate_pendinte(
    session: AsyncSession, tenant: Tenant, procent: int
) -> RezultatProcesareTwilio | None:
    """Caută cea mai recentă factură cu deductibilitate în așteptare (ex: combustibil,
    proaspăt extrasă) și o marchează cu procentul confirmat de user pe WhatsApp."""
    result = await session.execute(
        select(Invoice)
        .where(Invoice.tenant_id == tenant.id, Invoice.deductibility_pct.is_(None))
        .order_by(Invoice.creat_la.desc())
    )
    invoice = result.scalars().first()
    if invoice is None:
        return None

    invoice.deductibility_pct = procent
    session.add(invoice)
    await session.commit()

    return RezultatProcesareTwilio(
        mesaj=(
            f"✅ Am notat: factura {invoice.numar_factura} de la {invoice.nume_furnizor} "
            f"este deductibilă {procent}%."
        ),
        tip_detectat="deductibilitate",
    )


async def _salveaza_task_din_text(
    session: AsyncSession, tenant: Tenant, text: str, sursa: str
) -> Task:
    date_task = await extrage_task_din_text(text)
    task = Task(
        tenant_id=tenant.id,
        titlu_task=date_task.titlu_task,
        context_detaliat=date_task.context_detaliat,
        data_limita=date_task.data_limita,
        ora_limita=date_task.ora_limita,
        prioritate=PrioritateTask(date_task.prioritate.value),
        sursa=sursa,
    )
    session.add(task)
    await session.commit()
    await session.refresh(task)
    return task


# ---------------------------------------------------------------------------
# WEBHOOK WHATSAPP (Meta Cloud API)
# ---------------------------------------------------------------------------

@app.get("/webhook/whatsapp")
async def verify_whatsapp_webhook(
    hub_mode: str = Query(alias="hub.mode"),
    hub_verify_token: str = Query(alias="hub.verify_token"),
    hub_challenge: str = Query(alias="hub.challenge"),
) -> Response:
    """Validarea cerută de Meta la configurarea webhook-ului."""
    if hub_mode == "subscribe" and hub_verify_token == settings.whatsapp_verify_token:
        return Response(content=hub_challenge, media_type="text/plain")
    return Response(status_code=403, content="Token de verificare invalid.")


@app.post("/webhook/whatsapp")
async def receive_whatsapp_message(
    request: Request, session: AsyncSession = Depends(get_session)
) -> dict:
    payload = await request.json()
    whatsapp = WhatsAppClient()

    try:
        entry = payload["entry"][0]["changes"][0]["value"]
        messages = entry.get("messages")
        if not messages:
            # Poate fi un status update (delivered/read) — ignorăm.
            return {"status": "ignored"}

        message = messages[0]
        from_number = message["from"]

        tenant, tenant_settings = await _rezolva_tenant_dupa_numar(session, from_number)
        if tenant is None or tenant_settings is None:
            await whatsapp.send_text(
                from_number,
                "Numărul tău nu este asociat niciunui cont Plăți AI. Contactează administratorul.",
            )
            return {"status": "tenant_necunoscut"}

        if message["type"] == "document":
            await _proceseaza_factura_whatsapp(session, whatsapp, tenant, tenant_settings, message, from_number)
        elif message["type"] == "text":
            intrebare = message["text"]["body"]
            raspuns = await raspunde_intrebare_financiara(session, str(tenant.id), intrebare)
            await whatsapp.send_text(from_number, raspuns)
        else:
            await whatsapp.send_text(
                from_number, "Trimite factura ca document PDF sau pune o întrebare text."
            )

    except DuplicateInvoiceError as exc:
        await whatsapp.send_text(from_number, f"⚠️ {exc}")
        return {"status": "duplicat"}
    except Exception:
        logger.exception("Eroare la procesarea webhook-ului WhatsApp")
        return {"status": "error"}

    return {"status": "received"}


async def _rezolva_tenant_dupa_numar(
    session: AsyncSession, whatsapp_number: str
) -> tuple[Tenant | None, TenantSettings | None]:
    result = await session.execute(
        select(Tenant, TenantSettings)
        .join(TenantSettings, TenantSettings.tenant_id == Tenant.id)
        .where(TenantSettings.whatsapp_phone_number == whatsapp_number)
    )
    row = result.first()
    if row is None:
        return None, None
    return row[0], row[1]


class DuplicateInvoiceError(Exception):
    """Anti-Duplicate Shield: aceeași factură (furnizor + serie/număr) a fost deja
    înregistrată pentru firma asta — probabil trimisă de două ori din greșeală
    (poză + PDF, sau retrimisă pe WhatsApp)."""

    def __init__(self, nume_furnizor: str, numar_factura: str):
        self.nume_furnizor = nume_furnizor
        self.numar_factura = numar_factura
        super().__init__(
            f"Factura {numar_factura} de la {nume_furnizor} este deja înregistrată — nu am adăugat-o din nou."
        )


async def _verifica_duplicat(session: AsyncSession, tenant_id: uuid.UUID, date_extrase: InvoiceExtractionSchema) -> None:
    """Verificare de aplicație ÎNAINTE de insert (mesaj prietenos) — constraint-ul unic
    de la nivel de DB (uq_invoice_furnizor_serie) e ultima linie de apărare, nu prima."""
    if not date_extrase.cui_furnizor:
        return
    result = await session.execute(
        select(Invoice).where(
            Invoice.tenant_id == tenant_id,
            Invoice.cui_furnizor == date_extrase.cui_furnizor,
            Invoice.numar_factura == date_extrase.numar_factura,
        )
    )
    if result.first() is not None:
        raise DuplicateInvoiceError(date_extrase.nume_furnizor, date_extrase.numar_factura)


async def _creeaza_si_inregistreaza_factura(
    session: AsyncSession,
    tenant: Tenant,
    tenant_settings: TenantSettings,
    date_extrase: InvoiceExtractionSchema,
    sursa_whatsapp_message_id: str | None = None,
) -> Invoice:
    """Salvează factura extrasă (din Gemini sau introdusă manual) și o înregistrează în Oblio.
    Punct comun folosit atât de webhook-ul WhatsApp, cât și de endpoint-urile de indexare manuală.
    """
    await _verifica_duplicat(session, tenant.id, date_extrase)

    # Deductibilitate auto: „combustibil” are regim special (50%/100%, în funcție de uz
    # mixt/exclusiv-firmă) — rămâne NULL („în așteptare”) până userul confirmă pe WhatsApp
    # cu „50” sau „100” (vezi _proceseaza_text_twilio). Orice altă categorie e 100% implicit.
    deductibilitate = None if date_extrase.categorie_cheltuiala.value == "combustibil" else 100

    invoice = Invoice(
        tenant_id=tenant.id,
        nume_furnizor=date_extrase.nume_furnizor,
        cui_furnizor=date_extrase.cui_furnizor,
        iban_furnizor=date_extrase.iban_furnizor,
        numar_factura=date_extrase.numar_factura,
        suma_totala=date_extrase.suma_totala,
        tva=date_extrase.tva,
        moneda=date_extrase.moneda,
        data_emitere=date_extrase.data_emitere,
        data_scadenta=date_extrase.data_scadenta,
        status_plata=StatusPlata.NEPLATIT,
        sursa_whatsapp_message_id=sursa_whatsapp_message_id,
        categorie_cheltuiala=date_extrase.categorie_cheltuiala.value,
        deductibility_pct=deductibilitate,
    )
    session.add(invoice)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise DuplicateInvoiceError(date_extrase.nume_furnizor, date_extrase.numar_factura)
    await session.refresh(invoice)

    oblio_email = decrypt(tenant_settings.encrypted_oblio_email) if tenant_settings.encrypted_oblio_email else None
    oblio_key = decrypt(tenant_settings.encrypted_oblio_api_key) if tenant_settings.encrypted_oblio_api_key else None
    oblio_client = OblioClient(email=oblio_email, api_key=oblio_key)

    oblio_response = await oblio_client.inregistreaza_cheltuiala(invoice.model_dump())
    invoice.oblio_document_id = oblio_response.get("document_id")
    session.add(invoice)
    await session.commit()
    await session.refresh(invoice)

    return invoice


async def _proceseaza_factura_whatsapp(
    session: AsyncSession,
    whatsapp: WhatsAppClient,
    tenant: Tenant,
    tenant_settings: TenantSettings,
    message: dict,
    from_number: str,
) -> None:
    media_id = message["document"]["id"]
    file_bytes = await whatsapp.download_media(media_id)

    date_extrase = await extraie_factura(file_bytes, "application/pdf")
    invoice = await _creeaza_si_inregistreaza_factura(
        session, tenant, tenant_settings, date_extrase, sursa_whatsapp_message_id=message.get("id")
    )

    # NOTĂ: link-ul Stripe (Feature B) e menit în mod normal pentru FACTURI EMISE către
    # clienți, nu pentru cheltuielile primite procesate mai sus. Îl demonstrăm aici doar
    # pentru a arăta integrarea end-to-end investitorilor; în fluxul real de emitere,
    # apelul se face din modulul de facturare emisă (nescris încă în acest MVP).
    link_plata = genereaza_link_plata(str(invoice.id), invoice.suma_totala, invoice.moneda)

    mesaj_succes = (
        f"✅ Factura {invoice.numar_factura} de la {invoice.nume_furnizor} "
        f"({invoice.suma_totala} {invoice.moneda}) a fost înregistrată în Oblio "
        f"(ref: {invoice.oblio_document_id}).\n"
        f"Link plată (demo): {link_plata}"
    )
    await whatsapp.send_text(from_number, mesaj_succes)


# ---------------------------------------------------------------------------
# OPEN BANKING (Salt Edge — AIS + PIS) — conectare bancă reală + plăți automate
# către furnizori. Toate rutele folosesc _tenant_implicit() ca restul MVP-ului.
# SALTEDGE_MOCK=True implicit (vezi config.py) — comută din /dev-admin ca la Oblio/ANAF/Stripe.
# ---------------------------------------------------------------------------

_PROVIDER_DISPLAY_NAMES = {
    "bt_trans_oauth_client_ro_xf": "Banca Transilvania (Sandbox)",
    "fake_client_xf": "Fake Bank with Client Keys (Sandbox)",
    "fake_oauth_client_xf": "Fake OAuth Bank (Sandbox)",
}


@app.post("/api/v1/bank/connect")
async def bank_connect(session: AsyncSession = Depends(get_session)) -> dict:
    """Pornește conectarea unei bănci reale (Widget Salt Edge AIS). Reutilizează
    saltedge_default_customer_id din .env (Customer-ul deja creat manual în sandbox)
    dacă tenant-ul nu are deja unul propriu salvat."""
    tenant, _tenant_settings = await _tenant_implicit(session)
    saltedge = SaltEdgeClient()

    customer_id = settings.saltedge_default_customer_id
    return_to = f"{settings.frontend_base_url}/settings/integrations?saltedge_return=1"
    rezultat = await saltedge.creeaza_widget_conectare(customer_id, return_to)

    conexiune = BankConnection(
        tenant_id=tenant.id,
        saltedge_customer_id=customer_id,
        saltedge_connection_id=rezultat.get("connection_id"),
        nume_provider=_PROVIDER_DISPLAY_NAMES.get(
            settings.saltedge_provider_code_ais, settings.saltedge_provider_code_ais
        ),
        status=StatusConexiuneBancara.IN_ASTEPTARE,
    )
    session.add(conexiune)
    await session.commit()
    await session.refresh(conexiune)

    return {"connect_url": rezultat["connect_url"], "bank_connection_id": str(conexiune.id)}


@app.get("/api/v1/bank/connections")
async def bank_listeaza_conexiuni(session: AsyncSession = Depends(get_session)) -> list[BankConnection]:
    tenant, _tenant_settings = await _tenant_implicit(session)
    result = await session.execute(
        select(BankConnection).where(BankConnection.tenant_id == tenant.id).order_by(BankConnection.creat_la.desc())
    )
    return result.scalars().all()


@app.post("/api/v1/bank/connections/{bank_connection_id}/sync")
async def bank_sincronizeaza(
    bank_connection_id: str, session: AsyncSession = Depends(get_session)
) -> dict:
    """Trage conturile + tranzacțiile reale (AIS) pentru o conexiune și le salvează local —
    echivalentul apăsării „Reîmprospătează” după ce userul a terminat Widget-ul de conectare."""
    conexiune = await session.get(BankConnection, bank_connection_id)
    if conexiune is None:
        raise HTTPException(status_code=404, detail="Conexiune bancară inexistentă.")

    saltedge = SaltEdgeClient()
    conturi_saltedge = await saltedge.lista_conturi(conexiune.saltedge_connection_id or conexiune.saltedge_customer_id)

    conturi_noi = 0
    tranzactii_noi = 0
    for cont_raw in conturi_saltedge:
        result = await session.execute(
            select(BankAccount).where(BankAccount.saltedge_account_id == str(cont_raw["id"]))
        )
        cont = result.scalars().first()
        if cont is None:
            cont = BankAccount(
                tenant_id=conexiune.tenant_id,
                bank_connection_id=conexiune.id,
                saltedge_account_id=str(cont_raw["id"]),
            )
            conturi_noi += 1
        cont.nume = cont_raw.get("name")
        cont.iban = cont_raw.get("iban")
        cont.sold_curent = cont_raw.get("balance", 0.0)
        cont.moneda = cont_raw.get("currency_code", "RON")
        session.add(cont)
        await session.commit()
        await session.refresh(cont)

        tranzactii_saltedge = await saltedge.lista_tranzactii(
            conexiune.saltedge_connection_id or conexiune.saltedge_customer_id, cont.saltedge_account_id
        )
        for tx_raw in tranzactii_saltedge:
            existent = await session.execute(
                select(BankTransaction).where(BankTransaction.saltedge_transaction_id == str(tx_raw["id"]))
            )
            if existent.scalars().first() is not None:
                continue
            session.add(
                BankTransaction(
                    tenant_id=conexiune.tenant_id,
                    bank_account_id=cont.id,
                    saltedge_transaction_id=str(tx_raw["id"]),
                    suma=tx_raw.get("amount", 0.0),
                    moneda=tx_raw.get("currency_code", "RON"),
                    descriere=tx_raw.get("description"),
                    data_tranzactie=date.fromisoformat(tx_raw["made_on"]),
                )
            )
            tranzactii_noi += 1
        await session.commit()

    conexiune.status = StatusConexiuneBancara.ACTIVA
    conexiune.ultima_sincronizare = datetime.utcnow()
    session.add(conexiune)
    await session.commit()

    return {"conturi_noi": conturi_noi, "tranzactii_noi": tranzactii_noi}


@app.get("/api/v1/bank/accounts")
async def bank_listeaza_conturi(session: AsyncSession = Depends(get_session)) -> list[BankAccount]:
    tenant, _tenant_settings = await _tenant_implicit(session)
    result = await session.execute(select(BankAccount).where(BankAccount.tenant_id == tenant.id))
    return result.scalars().all()


@app.get("/api/v1/bank/transactions")
async def bank_listeaza_tranzactii(session: AsyncSession = Depends(get_session)) -> list[BankTransaction]:
    tenant, _tenant_settings = await _tenant_implicit(session)
    result = await session.execute(
        select(BankTransaction)
        .where(BankTransaction.tenant_id == tenant.id)
        .order_by(BankTransaction.data_tranzactie.desc())
    )
    return result.scalars().all()


class InitiazaPlata(BaseModel):
    invoice_id: str


@app.post("/api/v1/payments/initiate")
async def initiaza_plata_automata(
    payload: InitiazaPlata, session: AsyncSession = Depends(get_session)
) -> dict:
    """Plată automată (PIS) către furnizorul unei facturi Primite Neplătite — userul
    confirmă o singură dată în Widget-ul Salt Edge (bancă + consimțământ), fără să
    mai introducă manual IBAN/sumă în appul băncii."""
    tenant, _tenant_settings = await _tenant_implicit(session)
    invoice = await session.get(Invoice, payload.invoice_id)
    if invoice is None or invoice.tenant_id != tenant.id:
        raise HTTPException(status_code=404, detail="Factură inexistentă.")
    if not invoice.iban_furnizor:
        raise HTTPException(status_code=422, detail="Factura nu are IBAN de furnizor salvat.")
    if invoice.status_plata == StatusPlata.PLATIT:
        raise HTTPException(status_code=409, detail="Factura este deja marcată ca plătită.")

    existent = await session.execute(select(Payment).where(Payment.invoice_id == invoice.id))
    plata = existent.scalars().first()
    if plata is not None and plata.status in (StatusPlataPIS.IN_ASTEPTARE, StatusPlataPIS.PROCESARE, StatusPlataPIS.EXECUTATA):
        raise HTTPException(status_code=409, detail="Există deja o plată în curs/finalizată pentru această factură.")

    saltedge = SaltEdgeClient()
    return_to = f"{settings.frontend_base_url}/invoices?payment_return=1"
    try:
        rezultat = await saltedge.creeaza_plata(
            customer_id=settings.saltedge_default_customer_id,
            suma=invoice.suma_totala,
            moneda=invoice.moneda,
            iban_creditor=invoice.iban_furnizor,
            nume_creditor=invoice.nume_furnizor,
            descriere=f"Factura {invoice.numar_factura}",
            return_to=return_to,
        )
    except SaltEdgeApiError as exc:
        raise HTTPException(
            status_code=422, detail=f"Salt Edge a refuzat plata — {exc.error_class}: {exc.message}"
        )

    if plata is None:
        plata = Payment(
            tenant_id=tenant.id,
            invoice_id=invoice.id,
            suma=invoice.suma_totala,
            moneda=invoice.moneda,
            iban_creditor=invoice.iban_furnizor,
            nume_creditor=invoice.nume_furnizor,
            descriere=f"Factura {invoice.numar_factura}",
        )
    plata.saltedge_payment_id = rezultat.get("payment_id")
    plata.status = StatusPlataPIS.IN_ASTEPTARE
    plata.actualizat_la = datetime.utcnow()
    session.add(plata)
    await session.commit()
    await session.refresh(plata)

    return {"payment_url": rezultat["payment_url"], "payment_id": str(plata.id)}


@app.get("/api/v1/payments")
async def listeaza_plati(session: AsyncSession = Depends(get_session)) -> list[Payment]:
    tenant, _tenant_settings = await _tenant_implicit(session)
    result = await session.execute(
        select(Payment).where(Payment.tenant_id == tenant.id).order_by(Payment.creat_la.desc())
    )
    return result.scalars().all()


@app.post("/api/v1/payments/{payment_id}/refresh-status")
async def reimprospateaza_status_plata(
    payment_id: str, session: AsyncSession = Depends(get_session)
) -> Payment:
    """Interoghează Salt Edge pentru starea curentă a unei plăți PIS și o sincronizează
    local — apelat manual din GUI sau, ideal, primit automat prin /webhook/saltedge."""
    plata = await session.get(Payment, payment_id)
    if plata is None or plata.saltedge_payment_id is None:
        raise HTTPException(status_code=404, detail="Plată inexistentă.")

    saltedge = SaltEdgeClient()
    try:
        stare = await saltedge.status_plata(plata.saltedge_payment_id)
    except SaltEdgeApiError as exc:
        raise HTTPException(status_code=422, detail=f"{exc.error_class}: {exc.message}")
    plata.status = MAPARE_STATUS_PLATA.get(stare.get("status", ""), plata.status)
    plata.actualizat_la = datetime.utcnow()
    session.add(plata)

    if plata.status == StatusPlataPIS.EXECUTATA:
        invoice = await session.get(Invoice, plata.invoice_id)
        if invoice is not None:
            invoice.status_plata = StatusPlata.PLATIT
            session.add(invoice)

    await session.commit()
    await session.refresh(plata)
    return plata


@app.post("/webhook/saltedge")
async def webhook_saltedge(request: Request, session: AsyncSession = Depends(get_session)) -> dict:
    """Callback Salt Edge (AIS + PIS) — verifică semnătura înainte de a avea încredere
    în payload (vezi services/saltedge_client.py:verifica_semnatura_callback). Fail-closed:
    respinge orice callback nesemnat corect în afara mock-ului."""
    raw_body = await request.body()
    signature = request.headers.get("Signature", "")
    saltedge = SaltEdgeClient()

    if not saltedge.verifica_semnatura_callback(str(request.url), raw_body, signature):
        raise HTTPException(status_code=401, detail="Semnătură callback invalidă.")

    payload = await request.json()
    data = payload.get("data", {})
    logger.info("Callback Salt Edge primit: %s", data)

    connection_id = data.get("connection_id")
    if connection_id and data.get("stage") in ("success", "error"):
        result = await session.execute(
            select(BankConnection).where(BankConnection.saltedge_connection_id == str(connection_id))
        )
        conexiune = result.scalars().first()

        if conexiune is None:
            # Connections/Connect (real, nu mock) NU întoarce connection_id în răspunsul
            # inițial — îl aflăm abia acum, din callback. Adoptăm cea mai recentă
            # conexiune „în așteptare" fără connection_id încă salvat.
            fallback = await session.execute(
                select(BankConnection)
                .where(
                    BankConnection.saltedge_connection_id.is_(None),
                    BankConnection.status == StatusConexiuneBancara.IN_ASTEPTARE,
                )
                .order_by(BankConnection.creat_la.desc())
            )
            conexiune = fallback.scalars().first()
            if conexiune is not None:
                conexiune.saltedge_connection_id = str(connection_id)

        if conexiune is not None:
            conexiune.status = (
                StatusConexiuneBancara.ACTIVA
                if data["stage"] == "success"
                else StatusConexiuneBancara.EROARE
            )
            session.add(conexiune)
            await session.commit()

    # Destroy URL / Consent changes URL: Salt Edge trimite connection_id fără "stage"
    # când o conexiune e ștearsă/consimțământul revocat — marcăm conexiunea Revocată.
    if connection_id and "stage" not in data and ("removed_at" in data or data.get("consent_status") == "revoked"):
        result = await session.execute(
            select(BankConnection).where(BankConnection.saltedge_connection_id == str(connection_id))
        )
        conexiune = result.scalars().first()
        if conexiune is not None:
            conexiune.status = StatusConexiuneBancara.REVOCATA
            session.add(conexiune)
            await session.commit()

    # Câmpul cu ID-ul plății diferă după tipul evenimentului — callback-urile de test
    # trimise chiar de Salt Edge la salvarea URL-urilor din Dashboard folosesc "payment_id",
    # nu "id" cum presupuneam inițial (confirmat pe un callback real primit din sandbox).
    payment_id = data.get("id") or data.get("payment_id")
    if payment_id and data.get("status"):
        result = await session.execute(
            select(Payment).where(Payment.saltedge_payment_id == str(payment_id))
        )
        plata = result.scalars().first()
        if plata is not None:
            plata.status = MAPARE_STATUS_PLATA.get(data["status"], plata.status)
            plata.actualizat_la = datetime.utcnow()
            session.add(plata)
            await session.commit()

            if plata.status == StatusPlataPIS.EXECUTATA:
                invoice = await session.get(Invoice, plata.invoice_id)
                if invoice is not None:
                    invoice.status_plata = StatusPlata.PLATIT
                    session.add(invoice)
                    await session.commit()

    return {"status": "received"}


# ---------------------------------------------------------------------------
# PANOUL SUPREM DE ADMINISTRARE — rută ascunsă /dev-admin în GUI. CRUD complet pe
# facturi, comutatoare Mock/Real pentru integrările externe, Log Viewer și preview
# SAGA. Nu e protejat separat de restul API-ului (single-tenant, uz local/demo) —
# dacă asta ajunge vreodată multi-tenant public, adaugă autentificare aici.
# ---------------------------------------------------------------------------

class AdminInvoiceUpdate(BaseModel):
    suma_totala: float | None = None
    status_plata: StatusPlata | None = None
    numar_factura: str | None = None
    nume_furnizor: str | None = None
    data_scadenta: date | None = None


@app.patch("/api/v1/admin/invoices/{invoice_id}")
async def admin_actualizeaza_factura(
    invoice_id: str, payload: AdminInvoiceUpdate, session: AsyncSession = Depends(get_session)
) -> Invoice:
    """CRUD admin: editează manual orice câmp al unei facturi (sumă, status, scadență)
    direct din panoul /dev-admin, fără să treacă prin fluxul normal de extragere AI."""
    invoice = await session.get(Invoice, invoice_id)
    if invoice is None:
        raise HTTPException(status_code=404, detail="Factură inexistentă.")

    for camp, valoare in payload.model_dump(exclude_none=True).items():
        setattr(invoice, camp, valoare)

    session.add(invoice)
    await session.commit()
    await session.refresh(invoice)
    return invoice


@app.delete("/api/v1/admin/invoices/{invoice_id}")
async def admin_sterge_factura(invoice_id: str, session: AsyncSession = Depends(get_session)) -> dict:
    """CRUD admin: șterge o factură direct din DB — util pentru curățarea datelor de
    test înainte de un demo."""
    invoice = await session.get(Invoice, invoice_id)
    if invoice is None:
        raise HTTPException(status_code=404, detail="Factură inexistentă.")

    # O plată PIS inițiată pentru factura asta are invoice_id ca foreign key —
    # ștearsă întâi, cu commit separat: fără Relationship() ORM explicită între
    # Payment și Invoice, SQLAlchemy nu ordonează automat cele două DELETE-uri
    # într-un singur flush, iar Postgres respinge cu ForeignKeyViolationError.
    plata_asociata = await session.execute(select(Payment).where(Payment.invoice_id == invoice.id))
    plata = plata_asociata.scalars().first()
    if plata is not None:
        await session.delete(plata)
        await session.commit()

    await session.delete(invoice)
    await session.commit()
    return {"status": "sters", "id": invoice_id}


class AdminTransactionCreate(BaseModel):
    tip_factura: TipFactura = TipFactura.PRIMITA
    nume_furnizor: str
    numar_factura: str
    suma_totala: float
    moneda: str = "RON"
    data_emitere: date
    data_scadenta: date | None = None
    status_plata: StatusPlata = StatusPlata.NEPLATIT


@app.post("/api/v1/admin/invoices")
async def admin_creeaza_tranzactie(
    payload: AdminTransactionCreate, session: AsyncSession = Depends(get_session)
) -> Invoice:
    """CRUD admin: adaugă o tranzacție/factură direct din interfață, fără AI, fără
    upload — pentru pregătirea rapidă a scenariilor de demo."""
    tenant, _tenant_settings = await _tenant_implicit(session)
    invoice = Invoice(tenant_id=tenant.id, **payload.model_dump())
    session.add(invoice)
    await session.commit()
    await session.refresh(invoice)
    return invoice


@app.get("/api/v1/admin/mock-settings")
async def admin_obtine_mock_settings() -> dict:
    """Stare curentă a comutatoarelor Mock/Real pentru toate integrările externe."""
    return {
        "oblio_mock": settings.oblio_mock,
        "whatsapp_mock": settings.whatsapp_mock,
        "resend_mock": settings.resend_mock,
        "anaf_mock": settings.anaf_mock,
        "stripe_mock": settings.stripe_mock,
        "saltedge_mock": settings.saltedge_mock,
        "ai_provider": settings.ai_provider,
    }


class AdminMockSettingsUpdate(BaseModel):
    oblio_mock: bool | None = None
    whatsapp_mock: bool | None = None
    resend_mock: bool | None = None
    anaf_mock: bool | None = None
    stripe_mock: bool | None = None
    saltedge_mock: bool | None = None


@app.patch("/api/v1/admin/mock-settings")
async def admin_actualizeaza_mock_settings(payload: AdminMockSettingsUpdate) -> dict:
    """Comutator fizic Mock/Real: schimbă în timp real comportamentul backend-ului
    (in-memory, nu persistă la restart — pentru asta editează .env). Când e pe Mock,
    integrarea respectivă nu mai dă niciun request extern, folosește fixtures locale."""
    for camp, valoare in payload.model_dump(exclude_none=True).items():
        setattr(settings, camp, valoare)
        logger.info("[ADMIN] %s -> %s", camp, valoare)
    return await admin_obtine_mock_settings()


@app.get("/api/v1/admin/logs")
async def admin_obtine_loguri(limit: int = 50) -> list[dict]:
    """Log Viewer stil terminal: ultimele N înregistrări de log din tot backend-ul
    (erori CORS, crash-uri Whisper, excepții neprinse) — captate live în memorie,
    fără să sapi prin fișiere de log pe server."""
    return log_buffer_handler.ultimele(limit)


@app.get("/api/v1/admin/saga-preview")
async def admin_preview_saga(session: AsyncSession = Depends(get_session)) -> dict:
    """Preview-ul XML-ului SAGA înainte de trimitere pe mail — vezi exact ce s-ar
    genera, fără să declanșezi și trimiterea prin Resend."""
    tenant, _tenant_settings = await _tenant_implicit(session)
    inceput_luna = date.today().replace(day=1)
    result = await session.execute(
        select(Invoice).where(Invoice.tenant_id == tenant.id, Invoice.data_emitere >= inceput_luna)
    )
    invoices = list(result.scalars().all())
    xml_bytes = genereaza_xml_export(invoices, date.today())
    return {"xml": xml_bytes.decode("utf-8"), "numar_facturi": len(invoices)}


# ---------------------------------------------------------------------------
# AUTENTIFICARE (JWT) — strat aditiv, vezi services/auth.py
# ---------------------------------------------------------------------------


class RegisterRequest(BaseModel):
    email: str
    parola: str
    cui: str
    telefon_whatsapp: str | None = None


class LoginRequest(BaseModel):
    email: str
    parola: str


class AuthResponse(BaseModel):
    token: str
    tenant_id: uuid.UUID
    nume_firma: str


@app.post("/api/v1/auth/register")
async def auth_register(payload: RegisterRequest, session: AsyncSession = Depends(get_session)) -> AuthResponse:
    """Înregistrare cont nou: firma se auto-completează de la ANAF pe baza CUI-ului
    (nume, adresă, plătitor TVA), userul doar confirmă email + parolă."""
    result = await session.execute(select(User).where(User.email == payload.email))
    if result.first() is not None:
        raise HTTPException(status_code=409, detail="Există deja un cont cu acest email.")

    anaf = AnafClient()
    try:
        profil = await anaf.obtine_firma(payload.cui)
        nume_firma = profil.denumire
    except Exception:
        logger.exception("Nu am putut prelua firma de la ANAF la înregistrare (CUI %s)", payload.cui)
        nume_firma = f"Firmă CUI {payload.cui}"

    result_cui = await session.execute(select(Tenant).where(Tenant.cui == payload.cui))
    if result_cui.first() is not None:
        raise HTTPException(status_code=409, detail="Există deja o firmă înregistrată cu acest CUI.")

    tenant = Tenant(nume_firma=nume_firma, cui=payload.cui)
    session.add(tenant)
    await session.commit()
    await session.refresh(tenant)

    tenant_settings = TenantSettings(tenant_id=tenant.id)
    session.add(tenant_settings)

    user = User(
        tenant_id=tenant.id,
        email=payload.email,
        parola_hash=hash_parola(payload.parola),
        telefon_whatsapp=payload.telefon_whatsapp,
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)

    token = creeaza_token(user.id, tenant.id)
    return AuthResponse(token=token, tenant_id=tenant.id, nume_firma=nume_firma)


@app.post("/api/v1/auth/login")
async def auth_login(payload: LoginRequest, session: AsyncSession = Depends(get_session)) -> AuthResponse:
    result = await session.execute(select(User).where(User.email == payload.email))
    user = result.scalars().first()
    if user is None or not verifica_parola(payload.parola, user.parola_hash):
        raise HTTPException(status_code=401, detail="Email sau parolă incorectă.")

    tenant = await session.get(Tenant, user.tenant_id)
    token = creeaza_token(user.id, user.tenant_id)
    return AuthResponse(token=token, tenant_id=user.tenant_id, nume_firma=tenant.nume_firma)


# ---------------------------------------------------------------------------
# FACTURARE SAAS (Stripe) — abonamentul Plăți AI însuși, nu facturile clienților
# ---------------------------------------------------------------------------


class CheckoutRequest(BaseModel):
    email_client: str


@app.post("/api/v1/billing/checkout")
async def billing_checkout(payload: CheckoutRequest) -> dict:
    """Creează o sesiune Stripe Checkout pentru abonamentul lunar Plăți AI."""
    return await creeaza_checkout_session(payload.email_client)


@app.get("/api/v1/billing/invoice", response_class=Response)
async def billing_invoice(
    numar_factura: str,
    nume_client: str,
    email_client: str,
    suma_ron: float,
    luna_facturata: str,
) -> Response:
    """Factura proprie Plăți AI -> client, ca HTML gata de printat/exportat PDF."""
    html = genereaza_factura_saas_html(numar_factura, nume_client, email_client, suma_ron, luna_facturata)
    return Response(content=html, media_type="text/html")


# ---------------------------------------------------------------------------
# REGISTRU DE CASĂ VIRTUAL — vezi services/cash_ledger.py
# ---------------------------------------------------------------------------


class InregistreazaMiscareCasa(BaseModel):
    suma_ron: float
    tip: TipMiscareCasa
    descriere: str | None = None


@app.get("/api/v1/cash-ledger/balance")
async def cash_ledger_balance(session: AsyncSession = Depends(get_session)) -> dict:
    tenant, _tenant_settings = await _tenant_implicit(session)
    sold = await calculeaza_sold_casa(session, tenant.id)
    return {"sold_casa_ron": sold}


@app.get("/api/v1/cash-ledger")
async def cash_ledger_listeaza(session: AsyncSession = Depends(get_session)) -> list[CashLedger]:
    tenant, _tenant_settings = await _tenant_implicit(session)
    result = await session.execute(
        select(CashLedger).where(CashLedger.tenant_id == tenant.id).order_by(CashLedger.creat_la.desc())
    )
    return result.scalars().all()


@app.post("/api/v1/cash-ledger")
async def cash_ledger_adauga(
    payload: InregistreazaMiscareCasa, session: AsyncSession = Depends(get_session)
) -> dict:
    """Înregistrare manuală (din GUI) a unei mișcări de casă — echivalentul text/vocal
    al comenzii trimise pe WhatsApp, dar declanșat direct din site."""
    tenant, _tenant_settings = await _tenant_implicit(session)
    rezultat = await proceseaza_comanda_casa(
        session, tenant.id, payload.suma_ron, payload.tip, payload.descriere, sursa="manual"
    )
    return rezultat.model_dump()
