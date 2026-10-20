"""
Client WhatsApp (Meta Cloud API) — trimitere mesaje text + descărcare media.

Suportă un mod MOCK (WHATSAPP_MOCK=True, implicit) pentru testare end-to-end fără
credențiale Meta live: mesajele trimise sunt doar logate, iar "descărcarea" de media
citește un fișier PDF local de test (vezi tests/README.md). Comută WHATSAPP_MOCK=False
și completează access_token / phone_number_id reale când aplicația e conectată la
un număr WhatsApp Business live.
"""
import logging
from pathlib import Path

import httpx

from config import settings

logger = logging.getLogger("whatsapp_client")


class WhatsAppClient:
    def __init__(self) -> None:
        self.base_url = f"{settings.whatsapp_graph_url}/{settings.whatsapp_api_version}"
        self.phone_number_id = settings.whatsapp_phone_number_id
        self.access_token = settings.whatsapp_access_token
        self.mock = settings.whatsapp_mock

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.access_token}"}

    async def send_text(self, to: str, body: str) -> dict:
        if self.mock:
            logger.info("[WHATSAPP MOCK] -> %s: %s", to, body)
            return {"mock": True, "to": to, "body": body}

        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                f"{self.base_url}/{self.phone_number_id}/messages",
                headers=self._headers(),
                json={
                    "messaging_product": "whatsapp",
                    "to": to,
                    "type": "text",
                    "text": {"body": body},
                },
            )
            if response.status_code >= 400:
                logger.error("Eroare trimitere WhatsApp: %s", response.text)
            response.raise_for_status()
            return response.json()

    async def get_media_url(self, media_id: str) -> str:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(f"{self.base_url}/{media_id}", headers=self._headers())
            response.raise_for_status()
            return response.json()["url"]

    async def download_media(self, media_id: str) -> bytes:
        """Descarcă fișierul brut (ex: PDF-ul unei facturi) trimis pe WhatsApp."""
        if self.mock:
            sample_path = Path(settings.sample_invoice_path)
            if not sample_path.exists():
                raise FileNotFoundError(
                    f"WHATSAPP_MOCK=True dar nu există fișierul de test '{sample_path}'. "
                    "Adaugă un PDF de exemplu acolo (vezi tests/README.md)."
                )
            logger.info("[WHATSAPP MOCK] Descărcare media simulată din %s", sample_path)
            return sample_path.read_bytes()

        async with httpx.AsyncClient(timeout=60) as client:
            media_url = await self.get_media_url(media_id)
            response = await client.get(media_url, headers=self._headers())
            response.raise_for_status()
            return response.content
