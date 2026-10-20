"""
Date companii (ONRC), istoric financiar pe 8 ani, IBAN trezorerie.

Profilul de firmă (obtine_firma) e conectat LIVE la webservice-ul OFICIAL ANAF de
verificare a plătitorilor de TVA — public, gratuit, fără autentificare, fără
protecție anti-bot (documentație: https://static.anaf.ro/static/10/Anaf/Informatii_R/Servicii_web/doc_WS_V9.txt).
Nu depinde de settings.anaf_mock — e mereu real, fiindcă sursa e gratuită și de
încredere.

Restul (istoric financiar 8 ani, căutare firme, IBAN trezorerie) rămân pe Mock
Engine (tiparul din services/oblio.py) — demoanaf.ro, singura sursă terță
identificată pentru ele, e blocat de Cloudflare și cere plan Pro plătit prin MCP.
Când se rezolvă o sursă reală (Ministerul Finanțelor publică bilanțuri ca date
deschise, de investigat separat), ajustează doar `_real_*` de mai jos.
"""
import logging
import random
import uuid
from datetime import date
from typing import Optional

import httpx
from pydantic import BaseModel

from config import settings

logger = logging.getLogger("anaf_client")

_MOCK_LOG_PREFIX = "[ANAF MOCK]"

# Webservice oficial ANAF — verificare plătitor TVA + date de identificare firmă.
# Rate limit oficial: 1 request/secundă, max 100 CUI-uri per batch (aici trimitem
# mereu batch-uri de 1, pt. lookup-uri individuale de onboarding).
_ANAF_OFICIAL_URL = "https://webservicesp.anaf.ro/api/PlatitorTvaRest/v9/tva"


class Administrator(BaseModel):
    nume: str
    functie: Optional[str] = None


class CompanyProfile(BaseModel):
    cui: str
    denumire: str
    nr_reg_com: Optional[str] = None
    adresa: Optional[str] = None
    cod_caen: Optional[str] = None
    descriere_caen: Optional[str] = None
    stare: str = "activa"
    platitor_tva: bool = False
    data_inregistrare: Optional[str] = None
    administratori: list[Administrator] = []


class FinancialYear(BaseModel):
    an: int
    cifra_afaceri_ron: float
    profit_net_ron: float
    datorii_ron: float
    numar_angajati: int


class CompanySearchResult(BaseModel):
    cui: str
    denumire: str
    adresa: Optional[str] = None
    stare: str = "activa"


class TreasuryIban(BaseModel):
    iban: str
    denumire_trezorerie: str
    cod_fiscal_trezorerie: Optional[str] = None


class AnafClient:
    def __init__(self) -> None:
        self.mock = settings.anaf_mock
        self.base_url = settings.anaf_base_url

    async def obtine_firma(self, cui: str) -> CompanyProfile:
        """Mereu real — webservice-ul oficial ANAF e gratuit și fără autentificare,
        nu are sens să-l simulăm (spre deosebire de restul, care încă n-au sursă reală)."""
        return await self._real_firma(cui)

    async def obtine_financiare(self, cui: str) -> list[FinancialYear]:
        if self.mock:
            return self._mock_financiare(cui)
        return await self._real_financiare(cui)

    async def cauta_firme(self, query: str) -> list[CompanySearchResult]:
        if self.mock:
            return self._mock_cauta(query)
        return await self._real_cauta(query)

    async def cauta_iban_trezorerie(self, query: str, treasury: Optional[str] = None) -> list[TreasuryIban]:
        if self.mock:
            return self._mock_iban(query)
        return await self._real_iban(query, treasury)

    # ------------------------------------------------------------------
    # MOCK — date plauzibile, determinist generate din CUI/query (același
    # input -> mereu același rezultat, ca demo-ul să pară "stabil" la refresh).
    # ------------------------------------------------------------------

    def _mock_financiare(self, cui: str) -> list[FinancialYear]:
        rng = random.Random(cui + "-fin")
        an_curent = date.today().year
        cifra_baza = rng.uniform(200_000, 3_000_000)
        rezultat = []
        for i in range(8):
            an = an_curent - 1 - i
            factor = 1 + rng.uniform(-0.15, 0.25) * (8 - i) / 8
            cifra = round(cifra_baza * factor, 2)
            rezultat.append(
                FinancialYear(
                    an=an,
                    cifra_afaceri_ron=cifra,
                    profit_net_ron=round(cifra * rng.uniform(0.02, 0.15), 2),
                    datorii_ron=round(cifra * rng.uniform(0.05, 0.4), 2),
                    numar_angajati=rng.randint(1, 45),
                )
            )
        return sorted(rezultat, key=lambda f: f.an)

    def _mock_cauta(self, query: str) -> list[CompanySearchResult]:
        rng = random.Random(query)
        rezultate = []
        for i in range(min(5, max(1, len(query)))):
            cui_fals = str(rng.randint(10_000_000, 45_000_000))
            rezultate.append(
                CompanySearchResult(
                    cui=cui_fals,
                    denumire=f"{query.upper()} {rng.choice(['GRUP', 'INVEST', 'SERV', 'COM'])} SRL",
                    adresa=f"{rng.choice(['București', 'Cluj-Napoca', 'Iași', 'Brașov'])}",
                    stare="activa",
                )
            )
        return rezultate

    def _mock_iban(self, query: str) -> list[TreasuryIban]:
        rng = random.Random(query + "-iban")
        return [
            TreasuryIban(
                iban=f"RO{rng.randint(10,99)}TREZ{rng.randint(1000,9999)}{uuid.uuid4().hex[:10].upper()}",
                denumire_trezorerie=f"Trezoreria {rng.choice(['Sector 1', 'Sector 3', 'Cluj-Napoca', 'Craiova'])}",
                cod_fiscal_trezorerie="8609",
            )
        ]

    # ------------------------------------------------------------------
    # REAL — folosit doar când ANAF_MOCK=False. Ajustează parsarea răspunsului
    # (`data.json()...`) când avem confirmat schema reală de la demoanaf.ro.
    # ------------------------------------------------------------------

    async def _real_firma(self, cui: str) -> CompanyProfile:
        """Webservice oficial ANAF (v9) — verificare plătitor TVA + date de
        identificare. Cere CUI ca număr (fără prefixul "RO") și o dată de referință
        (folosim data curentă — API-ul întoarce starea firmei valabilă la acea dată)."""
        cui_curatat = "".join(ch for ch in cui if ch.isdigit())
        payload = [{"cui": int(cui_curatat), "data": date.today().isoformat()}]

        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.post(_ANAF_OFICIAL_URL, json=payload)
            response.raise_for_status()
            data = response.json()

        gasite = data.get("found", [])
        if not gasite:
            raise ValueError(f"CUI {cui} nu a fost găsit la ANAF (posibil radiat sau invalid).")

        info = gasite[0]
        generale = info.get("date_generale", {})
        scop_tva = info.get("inregistrare_scop_Tva", {})

        return CompanyProfile(
            cui=str(generale.get("cui", cui_curatat)),
            denumire=generale.get("denumire", "Necunoscut"),
            nr_reg_com=generale.get("nrRegCom") or None,
            adresa=generale.get("adresa") or None,
            cod_caen=generale.get("cod_CAEN") or None,
            descriere_caen=None,
            stare=generale.get("stare_inregistrare", "necunoscută"),
            platitor_tva=bool(scop_tva.get("scpTVA", False)),
            data_inregistrare=generale.get("data_inregistrare") or None,
            administratori=[],
        )

    async def _real_financiare(self, cui: str) -> list[FinancialYear]:
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.get(f"{self.base_url}/api/company/{cui}/financials")
            response.raise_for_status()
            data = response.json().get("data", response.json())
            return [FinancialYear(**item) for item in data]

    async def _real_cauta(self, query: str) -> list[CompanySearchResult]:
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.get(f"{self.base_url}/api/search", params={"q": query})
            response.raise_for_status()
            data = response.json().get("data", response.json())
            return [CompanySearchResult(**item) for item in data]

    async def _real_iban(self, query: str, treasury: Optional[str]) -> list[TreasuryIban]:
        async with httpx.AsyncClient(timeout=15) as client:
            params = {"q": query}
            if treasury:
                params["treasury"] = treasury
            response = await client.get(f"{self.base_url}/api/iban", params=params)
            response.raise_for_status()
            data = response.json().get("data", response.json())
            return [TreasuryIban(**item) for item in data]
