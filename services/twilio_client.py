"""
Client Twilio (WhatsApp Sandbox) — trimitere mesaje reale de confirmare + descărcare
media (PDF/audio) primite pe WhatsApp. Autentificare Basic Auth cu Account SID + Auth
Token, exact ca în consola Twilio.
"""
import logging

import httpx

from config import settings

logger = logging.getLogger("twilio_client")

_MESSAGES_URL = (
    f"https://api.twilio.com/2010-04-01/Accounts/{{account_sid}}/Messages.json"
)


def _normalizeaza_whatsapp(numar: str) -> str:
    """Twilio cere formatul 'whatsapp:+40712345678' — acceptăm numărul cu sau fără prefix."""
    numar = numar.strip()
    return numar if numar.startswith("whatsapp:") else f"whatsapp:{numar}"


async def trimite_whatsapp_twilio(catre: str, mesaj: str) -> None:
    """Trimite un mesaj WhatsApp real prin Twilio Sandbox, ca răspuns/confirmare
    către utilizatorul care a inițiat webhook-ul.
    """
    url = _MESSAGES_URL.format(account_sid=settings.twilio_account_sid)

    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(
            url,
            auth=(settings.twilio_account_sid, settings.twilio_auth_token),
            data={
                "From": _normalizeaza_whatsapp(settings.twilio_whatsapp_number),
                "To": _normalizeaza_whatsapp(catre),
                "Body": mesaj,
            },
        )
        if response.status_code >= 400:
            logger.error("Eroare trimitere WhatsApp via Twilio: %s", response.text)
        response.raise_for_status()


async def descarca_media_twilio(media_url: str) -> bytes:
    """Descarcă un fișier media primit pe WhatsApp — URL-urile Twilio sunt protejate
    și cer aceeași autentificare Basic Auth ca API-ul de mesaje.
    """
    async with httpx.AsyncClient(timeout=60, follow_redirects=True) as client:
        response = await client.get(
            media_url,
            auth=(settings.twilio_account_sid, settings.twilio_auth_token),
        )
        response.raise_for_status()
        return response.content
