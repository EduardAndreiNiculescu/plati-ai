"""
Client Salt Edge (Open Banking Gateway — AIS + PIS, API v6) — cu Mock Engine incorporat,
tiparul din services/oblio.py.

Când SALTEDGE_MOCK=True (implicit, până primim App-id + Secret reale din Client Dashboard
-> Applications -> API keys), NU se face niciun apel HTTP real: se simulează Widget-uri,
conturi, tranzacții și plăți plauzibile, determinist (seed pe input), logate cu prefixul
"[SALTEDGE MOCK]".

Când SALTEDGE_MOCK=False, se fac apeluri HTTP reale conform ghidului salvat în
saltedge-api-education.md (semnare RSA-SHA256 obligatorie doar în status Live — vezi
_semneaza_request, apelat necondiționat: no-op dacă nu există cheie privată setată).
"""
import base64
import hashlib
import logging
import random
import time
import uuid
from datetime import date, datetime, timedelta, timezone
from typing import Any, Optional

import httpx

from config import settings

logger = logging.getLogger("saltedge_client")

_MOCK_LOG_PREFIX = "[SALTEDGE MOCK]"

# Vocabularul real de statusuri Payments (confirmat din API Reference — vezi
# saltedge-data-enrichment-api.md nu conține asta, dar userul a pastat separat pagina
# Payments): initiated -> ... -> settled/executed (succes) sau failed. Nu "success"/
# "in_progress" cum presupusesem inițial la prima versiune a integrării.
from models import StatusPlataPIS  # noqa: E402  (import local, evită ciclu la import time)

MAPARE_STATUS_PLATA = {
    "initiated": StatusPlataPIS.IN_ASTEPTARE,
    "initiated_info_required": StatusPlataPIS.IN_ASTEPTARE,
    "authorizing": StatusPlataPIS.PROCESARE,
    "authorized": StatusPlataPIS.PROCESARE,
    "settled": StatusPlataPIS.EXECUTATA,
    "executed": StatusPlataPIS.EXECUTATA,
    "failed": StatusPlataPIS.ESUATA,
}


def _id_fals(prefix: str, seed: str) -> str:
    """ID-uri Salt Edge sunt integer 64-bit ca string — generăm unul plauzibil,
    determinist pe (prefix, seed), ca aceeași factură să dea mereu același payment_id
    mock, dar ca ID-uri diferite (ex: tranzacții multiple pe același cont) să nu coincidă."""
    rng = random.Random(f"{prefix}:{seed}")
    return str(rng.randint(10**17, 9 * 10**17))


class SaltEdgeClient:
    def __init__(self) -> None:
        self.mock = settings.saltedge_mock
        self.base_url = settings.saltedge_base_url

    def _headers(self, method: str, url: str, body: str = "") -> dict[str, str]:
        headers = {
            "App-id": settings.saltedge_app_id,
            "Secret": settings.saltedge_secret,
            "Content-Type": "application/json",
        }
        if settings.saltedge_private_key_pem:
            headers.update(self._semneaza_request(method, url, body))
        return headers

    def _semneaza_request(self, method: str, url: str, body: str) -> dict[str, str]:
        """Semnare RSA-SHA256 obligatorie doar când statusul aplicației e Live —
        vezi saltedge-api-education.md §3.2. No-op sigur dacă nu avem cheie privată
        (ex: cont încă în Test) — Salt Edge nu cere semnătura până la Live."""
        try:
            from cryptography.hazmat.primitives import hashes, serialization
            from cryptography.hazmat.primitives.asymmetric import padding
        except ImportError:
            logger.warning("Pachetul 'cryptography' lipsește — request nesemnat.")
            return {}

        expires_at = int(time.time()) + 60
        payload = f"{expires_at}|{method.upper()}|{url}|{body}".encode("utf-8")
        private_key = serialization.load_pem_private_key(
            settings.saltedge_private_key_pem.encode("utf-8"), password=None
        )
        signature = private_key.sign(payload, padding.PKCS1v15(), hashes.SHA256())
        return {
            "Expires-at": str(expires_at),
            "Signature": base64.b64encode(signature).decode("utf-8"),
        }

    # ------------------------------------------------------------------
    # AIS — Account Information (conectare bancă, conturi, tranzacții)
    # ------------------------------------------------------------------

    async def creeaza_widget_conectare(
        self, customer_id: str, return_to: str
    ) -> dict[str, Any]:
        """Connections/Connect — întoarce connect_url-ul Widget-ului unde userul își
        alege banca și se autentifică. În Pending/Test, doar bănci Fake (fake_oauth_client_xf).

        IMPORTANT: răspunsul real conține DOAR `connect_url`/`expires_at`/`customer_id` —
        NU și `connection_id` (spre deosebire de ce presupuneam inițial). ID-ul conexiunii
        e cunoscut abia din callback-ul Success (vezi main.py:webhook_saltedge, care are
        un fallback de corelare pe „cea mai recentă conexiune în așteptare” pentru asta)."""
        if self.mock:
            return await self._mock_widget_conectare(customer_id)

        payload = {
            "data": {
                "customer_id": customer_id,
                # Valori valide confirmate din API Reference: holder_info, accounts,
                # balance, transactions — NU "account_details"/"transactions_details".
                "consent": {"scopes": ["accounts", "balance", "transactions"]},
                "attempt": {"return_to": return_to, "locale": "ro"},
                "provider": {
                    "code": settings.saltedge_provider_code_ais,
                    "include_sandboxes": True,
                },
                "return_connection_id": True,
            }
        }
        return await self._post("/connections/connect", payload)

    async def _mock_widget_conectare(self, customer_id: str) -> dict[str, Any]:
        connection_id = _id_fals("conn", customer_id + str(time.time()))
        connect_url = f"https://www.saltedge.com/mock-widget/connect/{connection_id}"
        logger.info(
            "%s Widget conectare generat | customer_id=%s | connection_id=%s",
            _MOCK_LOG_PREFIX, customer_id, connection_id,
        )
        return {"mock": True, "connect_url": connect_url, "connection_id": connection_id}

    async def lista_conturi(self, connection_id: str) -> list[dict[str, Any]]:
        """Accounts/List — conturile reale sincronizate pentru o Connection."""
        if self.mock:
            return self._mock_lista_conturi(connection_id)
        data = await self._get("/accounts", {"connection_id": connection_id})
        return data.get("data", [])

    def _mock_lista_conturi(self, connection_id: str) -> list[dict[str, Any]]:
        rng = random.Random(connection_id)
        conturi = [
            {
                "id": _id_fals("acc1", connection_id),
                "name": "Cont Curent RON",
                "iban": f"RO{rng.randint(10, 99)}BTRL{rng.randint(10**13, 10**14 - 1)}",
                "balance": round(rng.uniform(5000, 150000), 2),
                "currency_code": "RON",
            },
        ]
        logger.info("%s Listă conturi (mock) | connection_id=%s | %d cont(uri)",
                     _MOCK_LOG_PREFIX, connection_id, len(conturi))
        return conturi

    async def lista_tranzactii(self, connection_id: str, account_id: str) -> list[dict[str, Any]]:
        """Transactions/List — tranzacțiile unui cont. Paginare reală: loop pe
        meta.next_id, dar în mock întoarcem direct un set mic, plauzibil."""
        if self.mock:
            return self._mock_lista_tranzactii(account_id)
        data = await self._get(
            "/transactions", {"connection_id": connection_id, "account_id": account_id}
        )
        return data.get("data", [])

    def _mock_lista_tranzactii(self, account_id: str) -> list[dict[str, Any]]:
        rng = random.Random(account_id)
        furnizori = ["Dedeman SRL", "Digi Romania SA", "OMV Petrom", "Orange Romania SA", "Metro Cash & Carry"]
        tranzactii = []
        for i in range(6):
            zi = date.today() - timedelta(days=rng.randint(1, 20))
            tranzactii.append({
                "id": _id_fals(f"tx{i}", account_id),
                "amount": -round(rng.uniform(50, 3000), 2),
                "currency_code": "RON",
                "description": rng.choice(furnizori),
                "made_on": zi.isoformat(),
            })
        logger.info("%s Listă tranzacții (mock) | account_id=%s | %d tranzacții",
                     _MOCK_LOG_PREFIX, account_id, len(tranzactii))
        return tranzactii

    # ------------------------------------------------------------------
    # PIS — Payment Initiation (plăți automate către furnizori)
    # ------------------------------------------------------------------

    async def creeaza_plata(
        self,
        customer_id: str,
        suma: float,
        moneda: str,
        iban_creditor: str,
        nume_creditor: str,
        descriere: str,
        return_to: str,
    ) -> dict[str, Any]:
        """Payments/Create — inițiază o plată SEPA (EUR) sau Domestic (orice altă
        monedă, ex: RON). Întoarce payment_url-ul Widget-ului unde userul confirmă
        (autentificare bancă + consimțământ), o singură dată per plată — nu se mișcă
        niciun ban fără confirmarea explicită a userului în Widget."""
        if self.mock:
            return self._mock_creeaza_plata(customer_id, suma, moneda, iban_creditor, nume_creditor, descriere)

        # Schemă confirmată din API Reference-ul real (Payments/Create) — versiunea
        # inițială a acestui client greșea pe 3 fronturi: URL (`/payments` în loc de
        # `/payments/create`), forma payload-ului (`provider_code`/`template`/`fields`
        # plate în loc de `provider`/`template_identifier`/`payment_attributes`
        # imbricate) și un câmp obligatoriu lipsă (`customer_ip_address`).
        #
        # Template: SEPA e literalmente "Single EURO Payments Area" — suportă STRICT
        # EUR, indiferent de bancă (confirmat cu eroarea reală "provider does not
        # support currency RON for this template"). Pentru facturi în RON (cazul
        # normal pentru o firmă românească), folosim template-ul DOMESTIC, care nu are
        # monedă fixă.
        template_identifier = "SEPA" if moneda.upper() == "EUR" else "DOMESTIC"

        payload = {
            "data": {
                "payment_attributes": {
                    "amount": f"{suma:.2f}",
                    "currency_code": moneda,
                    "creditor_iban": iban_creditor,
                    "creditor_name": nume_creditor,
                    "description": descriere,
                    "end_to_end_id": uuid.uuid4().hex[:15],
                    # Nu avem un IP real de end-user în acest flux (firma își plătește
                    # singură furnizorii, nu e un checkout expus clienților) — placeholder.
                    "customer_ip_address": "127.0.0.1",
                },
                "template_identifier": template_identifier,
                "customer_id": customer_id,
                "provider": {
                    "code": settings.saltedge_provider_code_pis,
                    "include_sandboxes": True,
                },
                "attempt": {
                    "return_to": return_to,
                    "locale": "ro",
                },
            }
        }
        return await self._post("/payments/create", payload)

    def _mock_creeaza_plata(
        self, customer_id: str, suma: float, moneda: str, iban_creditor: str, nume_creditor: str, descriere: str
    ) -> dict[str, Any]:
        payment_id = _id_fals("pay", f"{customer_id}{iban_creditor}{suma}{descriere}")
        payment_url = f"https://www.saltedge.com/mock-widget/pay/{payment_id}"
        logger.info(
            "%s Plată creată (mock) | payment_id=%s | %s %s -> %s (%s)",
            _MOCK_LOG_PREFIX, payment_id, suma, moneda, nume_creditor, iban_creditor,
        )
        return {"mock": True, "payment_id": payment_id, "payment_url": payment_url, "status": "initiated"}

    async def status_plata(self, payment_id: str) -> dict[str, Any]:
        """Payments/Show (GET) — citește starea curentă a plății. Funcționează mereu,
        indiferent dacă plata a ajuns deja la un status final sau nu.

        Payments/Refresh (PUT) ar forța o reverificare live cu banca, dar Salt Edge
        respinge explicit acest apel (`PaymentCannotBeRefreshed`) odată ce plata a
        ajuns la un status final (settled/executed/failed) — deci Refresh e util doar
        cât timp plata e încă în curs; Show e sursa de adevăr universală."""
        if self.mock:
            return self._mock_status_plata(payment_id)
        data = await self._get(f"/payments/{payment_id}", {})
        return data.get("data", {})

    def _mock_status_plata(self, payment_id: str) -> dict[str, Any]:
        # Determinist: same payment_id -> same "random" outcome, ca demo-ul să fie stabil.
        # Vocabular real de statusuri (settled/executed = succes final) — vezi MAPARE_STATUS_PLATA.
        rng = random.Random(payment_id)
        status = rng.choices(["settled", "authorizing", "failed"], weights=[70, 20, 10])[0]
        return {"id": payment_id, "status": status, "mock": True}

    # ------------------------------------------------------------------
    # Verificare semnătură callback (webhook Salt Edge)
    # ------------------------------------------------------------------

    def verifica_semnatura_callback(self, callback_url: str, raw_body: bytes, signature_b64: str) -> bool:
        """Verifică autenticitatea unui callback Salt Edge — vezi
        saltedge-api-education.md §4.1. Necesită cheia publică Salt Edge (nu cea proprie!),
        publicată de ei; fără ea nu putem verifica — respingem în mod sigur (fail-closed)
        în afara mock-ului."""
        if self.mock:
            logger.info("%s Callback acceptat fără verificare (mock mode).", _MOCK_LOG_PREFIX)
            return True
        # TODO: încarcă cheia publică Salt Edge curentă (rotește — vezi header
        # Signature-key-version) și verifică `signature_b64` peste
        # f"{callback_url}|{raw_body.decode()}" cu RSA-SHA256, nu doar un hash simplu.
        logger.warning("Verificare semnătură Salt Edge nu e încă implementată complet — refuz callback-ul.")
        return False

    # ------------------------------------------------------------------
    # HTTP intern
    # ------------------------------------------------------------------

    def _verifica_raspuns(self, response: httpx.Response) -> None:
        """Loghează întotdeauna corpul răspunsului la erori (Salt Edge întoarce
        {"error": {"class", "message", "documentation_url", "request_id"}} — vezi
        saltedge-api-education.md §6) și ridică SaltEdgeApiError cu detaliile exacte,
        în loc de un httpx.HTTPStatusError opac fără corp de răspuns."""
        if response.is_success:
            return
        try:
            corp = response.json()
        except ValueError:
            corp = {"raw": response.text}
        eroare = corp.get("error", {}) if isinstance(corp, dict) else {}
        logger.error(
            "Salt Edge a răspuns %s pentru %s %s | class=%s | message=%s | corp complet=%s",
            response.status_code, response.request.method, response.request.url,
            eroare.get("class"), eroare.get("message"), corp,
        )
        raise SaltEdgeApiError(
            status_code=response.status_code,
            error_class=eroare.get("class", "Necunoscut"),
            message=eroare.get("message", response.text[:500]),
        )

    async def _get(self, path: str, params: dict[str, Any]) -> dict[str, Any]:
        url = f"{self.base_url}{path}"
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(url, params=params, headers=self._headers("GET", url))
            self._verifica_raspuns(response)
            return response.json()

    async def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        import json

        url = f"{self.base_url}{path}"
        body = json.dumps(payload)
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(url, content=body, headers=self._headers("POST", url, body))
            self._verifica_raspuns(response)
            return response.json().get("data", {})

    async def _put(self, path: str) -> dict[str, Any]:
        url = f"{self.base_url}{path}"
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.put(url, headers=self._headers("PUT", url))
            self._verifica_raspuns(response)
            return response.json().get("data", {})


class SaltEdgeApiError(Exception):
    """Ridicată când Salt Edge întoarce un cod de eroare — poartă class/message
    exacte din corpul răspunsului lor, ca endpoint-urile din main.py să poată arăta
    userului mesajul real (ex: „PaymentTemplateNotSupported: ...") în loc de 500 opac."""

    def __init__(self, status_code: int, error_class: str, message: str):
        self.status_code = status_code
        self.error_class = error_class
        self.message = message
        super().__init__(f"[{error_class}] {message}")
