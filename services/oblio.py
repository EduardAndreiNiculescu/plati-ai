"""
Client Oblio — cu Mock Engine incorporat.

Când OBLIO_MOCK=True (implicit, până primim credențialele reale luni), NU se face
niciun apel HTTP real: se simulează un răspuns de succes și se loghează local
operațiunea, returnând un ID fictiv de document.

Când OBLIO_MOCK=False, se folosesc apelurile HTTP reale conform Oblio API v2
pentru autentificare + înregistrare cheltuieli.
"""
import logging
import uuid
from datetime import datetime, timezone
from typing import Any

import httpx

from config import settings

logger = logging.getLogger("oblio_client")

_MOCK_LOG_PREFIX = "[OBLIO MOCK]"


class OblioClient:
    def __init__(self, email: str | None = None, api_key: str | None = None) -> None:
        # `email` / `api_key` vin din TenantSettings, decriptate — vezi services/crypto.py.
        self.email = email
        self.api_key = api_key
        self.mock = settings.oblio_mock

    async def _authenticate(self, client: httpx.AsyncClient) -> str:
        """Oblio API v2: obținere Bearer token pe baza email + secret API key."""
        response = await client.post(
            f"{settings.oblio_api_base_url}/authorize/token",
            data={"client_id": self.email, "client_secret": self.api_key},
        )
        response.raise_for_status()
        return response.json()["access_token"]

    async def inregistreaza_cheltuiala(self, invoice_data: dict[str, Any]) -> dict[str, Any]:
        """Înregistrează o cheltuială (factură primită) în Oblio.

        Returnează un dict cu cel puțin cheia `document_id`.
        """
        if self.mock:
            return await self._mock_inregistreaza_cheltuiala(invoice_data)
        return await self._real_inregistreaza_cheltuiala(invoice_data)

    async def _mock_inregistreaza_cheltuiala(self, invoice_data: dict[str, Any]) -> dict[str, Any]:
        fake_document_id = f"MOCK-{uuid.uuid4().hex[:10].upper()}"
        logger.info(
            "%s Simulare înregistrare cheltuială | furnizor=%s | factura=%s | suma=%s %s | document_id=%s",
            _MOCK_LOG_PREFIX,
            invoice_data.get("nume_furnizor"),
            invoice_data.get("numar_factura"),
            invoice_data.get("suma_totala"),
            invoice_data.get("moneda"),
            fake_document_id,
        )
        return {
            "status": "success",
            "mock": True,
            "document_id": fake_document_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    async def _real_inregistreaza_cheltuiala(self, invoice_data: dict[str, Any]) -> dict[str, Any]:
        # TODO(luni): validează payload-ul exact conform documentației Oblio API v2
        # (endpoint /docs/expense sau /nir, în funcție de tipul de cheltuială configurat
        # pentru tenant). Mapările de mai jos sunt un punct de plecare rezonabil.
        async with httpx.AsyncClient(timeout=30) as client:
            token = await self._authenticate(client)
            payload = {
                "seriesName": (invoice_data.get("numar_factura") or "").split("-")[0] or "FACT",
                "supplierName": invoice_data.get("nume_furnizor"),
                "supplierCif": invoice_data.get("cui_furnizor"),
                "issueDate": str(invoice_data.get("data_emitere")),
                "dueDate": str(invoice_data.get("data_scadenta") or ""),
                "total": invoice_data.get("suma_totala"),
                "vatValue": invoice_data.get("tva"),
                "currency": invoice_data.get("moneda", "RON"),
            }
            response = await client.post(
                f"{settings.oblio_api_base_url}/docs/expense",
                headers={"Authorization": f"Bearer {token}"},
                json=payload,
            )
            response.raise_for_status()
            data = response.json()
            return {
                "status": "success",
                "mock": False,
                "document_id": str(data.get("data", {}).get("id", "")),
                "raw": data,
            }
