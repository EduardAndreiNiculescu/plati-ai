"""
Client Resend — export automat pe email către contabilă, cu Mock Engine incorporat.

Când RESEND_MOCK=True (implicit, până primim cheia reală de la resend.com), NU se
face niciun apel HTTP real: se simulează un răspuns de succes și se loghează local
conținutul email-ului. Când RESEND_MOCK=False, se folosește API-ul real Resend
(POST https://api.resend.com/emails).
"""
import logging
import uuid
from datetime import datetime, timezone
from typing import Any

import httpx

from config import settings

logger = logging.getLogger("resend_client")

_MOCK_LOG_PREFIX = "[RESEND MOCK]"
_RESEND_API_URL = "https://api.resend.com/emails"


class ResendClient:
    def __init__(self) -> None:
        self.mock = settings.resend_mock

    async def trimite_export_facturi(
        self, catre: str, subiect: str, html: str
    ) -> dict[str, Any]:
        if self.mock:
            return await self._mock_trimite(catre, subiect, html)
        return await self._real_trimite(catre, subiect, html)

    async def _mock_trimite(self, catre: str, subiect: str, html: str) -> dict[str, Any]:
        fake_id = f"MOCK-{uuid.uuid4().hex[:10]}"
        logger.info(
            "%s Simulare trimitere email | catre=%s | subiect=%s | lungime_html=%d | id=%s",
            _MOCK_LOG_PREFIX,
            catre,
            subiect,
            len(html),
            fake_id,
        )
        return {"status": "success", "mock": True, "id": fake_id, "timestamp": datetime.now(timezone.utc).isoformat()}

    async def _real_trimite(self, catre: str, subiect: str, html: str) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                _RESEND_API_URL,
                headers={"Authorization": f"Bearer {settings.resend_api_key}"},
                json={
                    "from": settings.resend_from_email,
                    "to": [catre],
                    "subject": subiect,
                    "html": html,
                },
            )
            response.raise_for_status()
            data = response.json()
            return {"status": "success", "mock": False, "id": data.get("id"), "raw": data}
