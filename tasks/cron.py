"""
FEATURE C: Job programat care verifică facturile neplătite cu scadență apropiată
(< settings.scadenta_alerta_ore) și trimite alerte pe WhatsApp. Rulat prin APScheduler
(alternativă simplă la Celery Beat — vezi scheduler.py).
"""
import logging
from datetime import date, timedelta

from sqlmodel import select

from config import settings
from database import async_session_factory
from models import Invoice, StatusPlata, TenantSettings
from services.fiscal import calculeaza_runway
from services.whatsapp import WhatsAppClient

logger = logging.getLogger("cron_scadente")

# Deduplicare în memorie: nu retrimitem alerta de runway la fiecare rulare a cron-ului
# (implicit la fiecare oră) dacă am mai trimis-o azi pentru același tenant.
_ultima_alerta_runway: dict[str, date] = {}


async def verifica_runway_risc() -> None:
    """Radarul de cashflow (services/fiscal.py:calculeaza_runway) există și pe dashboard,
    dar userul nu stă cu ochii pe el non-stop — dacă statusul devine "risc", trimitem
    proactiv același mesaj și pe WhatsApp, o singură dată pe zi per tenant."""
    async with async_session_factory() as session:
        result = await session.execute(select(TenantSettings))
        whatsapp = WhatsAppClient()

        for tenant_settings in result.scalars().all():
            if not tenant_settings.whatsapp_phone_number:
                continue

            runway = await calculeaza_runway(session, tenant_settings)
            if runway.status != "risc":
                continue

            tenant_id_str = str(tenant_settings.tenant_id)
            if _ultima_alerta_runway.get(tenant_id_str) == date.today():
                continue

            try:
                await whatsapp.send_text(tenant_settings.whatsapp_phone_number, f"🚨 {runway.mesaj}")
                _ultima_alerta_runway[tenant_id_str] = date.today()
                logger.info("Alertă runway trimisă pentru tenant %s", tenant_id_str)
            except Exception:
                logger.exception("Nu s-a putut trimite alerta de runway pentru tenant %s", tenant_id_str)


async def verifica_facturi_scadente() -> None:
    prag = date.today() + timedelta(hours=settings.scadenta_alerta_ore)
    whatsapp = WhatsAppClient()

    async with async_session_factory() as session:
        result = await session.execute(
            select(Invoice, TenantSettings)
            .join(TenantSettings, TenantSettings.tenant_id == Invoice.tenant_id)
            .where(
                Invoice.status_plata != StatusPlata.PLATIT,
                Invoice.data_scadenta.is_not(None),
                Invoice.data_scadenta <= prag,
            )
        )
        for invoice, tenant_settings in result.all():
            if not tenant_settings.whatsapp_phone_number:
                continue
            mesaj = (
                f"⚠️ Atenție: factura {invoice.numar_factura} de la {invoice.nume_furnizor} "
                f"({invoice.suma_totala} {invoice.moneda}) are scadența pe "
                f"{invoice.data_scadenta.strftime('%d.%m.%Y')}."
            )
            try:
                await whatsapp.send_text(tenant_settings.whatsapp_phone_number, mesaj)
                logger.info("Alertă scadență trimisă pentru factura %s", invoice.id)
            except Exception:
                logger.exception("Nu s-a putut trimite alerta pentru factura %s", invoice.id)
