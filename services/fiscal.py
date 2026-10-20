"""
Reguli fiscale România 2026 pentru microîntreprinderi — calendarul de obligații
Iulie-August 2026, monitorizarea pragului legal de TVA și bilanțul interimar de
dividende pe trimestrul 2.

Încasările T2 sunt simulate (vezi TenantSettings.incasari_t2_ron); cheltuielile T2
se calculează din facturile reale din tabela `invoices`.
"""
from collections import defaultdict
from datetime import date, timedelta
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from models import Invoice, StatusPlata, TenantSettings, TipFactura

# Fereastra pentru agregarea cheltuielilor pe categorie (widget dashboard).
CHELTUIELI_CATEGORIE_ZILE = 30

PRAG_TVA_LEGAL_RON = 300_000.0
# Sub acest procent din plafon considerăm situația "ok"; peste -> avertizare.
PRAG_TVA_AVERTIZARE_PROCENT = 85.0
# 1% dacă firma are cel puțin un angajat (avem regulă de plată salarii -> presupunem 1 angajat),
# altfel legea impune 3%. Ajustează manual dacă vector_fiscal-ul firmei diferă.
COTA_IMPOZIT_MICRO_PROCENT = 1.0
COTA_IMPOZIT_DIVIDENDE_PROCENT = 8.0

T2_START = date(2026, 4, 1)
T2_END = date(2026, 6, 30)

# Orizontul de predicție pentru runway/cashflow — suficient să prindă cel puțin
# un ciclu complet de scadențe fiscale (salarii + declarații lunare).
ORIZONT_RUNWAY_ZILE = 90


class EvenimentFiscal(BaseModel):
    data: date
    titlu: str
    tip: str
    severitate: Literal["critic", "important", "atentie"]
    suma_estimata_ron: Optional[float] = None


class ImpozitTrimestrial(BaseModel):
    incasari_t2_ron: float
    cota_procent: float
    suma_datorata_ron: float
    data_scadenta: date


class BilantDividende(BaseModel):
    incasari_t2_ron: float
    cheltuieli_t2_ron: float
    profit_brut_t2_ron: float
    impozit_dividende_ron: float
    profit_net_disponibil_dividende_ron: float


class PragTva(BaseModel):
    plafon_legal_ron: float
    incasari_curente_ron: float
    procent_atins: float
    status: Literal["ok", "avertizare", "depasit"]
    diferenta_pana_la_prag_ron: float


class MiscareCashflow(BaseModel):
    data: date
    titlu: str
    suma_ron: float  # negativ = ieșire, pozitiv = intrare


class RunwayPrediction(BaseModel):
    sold_curent_ron: float
    orizont_zile: int
    miscari: list[MiscareCashflow]
    prima_zi_pe_zero: Optional[date] = None
    suma_necesara_ron: float = 0.0
    status: Literal["ok", "risc"]
    mesaj: str


class CalendarAnalytics(BaseModel):
    data_referinta: date
    evenimente: list[EvenimentFiscal]
    impozit_trimestrial_q2: ImpozitTrimestrial
    bilant_dividende_t2: BilantDividende
    prag_tva: PragTva
    runway: RunwayPrediction


def _evenimente_fixe(an: int = 2026) -> list[EvenimentFiscal]:
    return [
        EvenimentFiscal(data=date(an, 7, 10), titlu="Plată salarii", tip="salarii", severitate="atentie"),
        EvenimentFiscal(
            data=date(an, 7, 25),
            titlu="D112 + D300 + Impozit Trimestrial Q2 (Microîntreprindere)",
            tip="cumulat_critic",
            severitate="critic",
        ),
        EvenimentFiscal(data=date(an, 8, 10), titlu="Plată salarii", tip="salarii", severitate="atentie"),
        EvenimentFiscal(data=date(an, 8, 25), titlu="D112 + D300", tip="declaratii", severitate="important"),
    ]


async def _cheltuieli_t2(session: AsyncSession, tenant_id: UUID) -> float:
    result = await session.execute(
        select(Invoice).where(
            Invoice.tenant_id == tenant_id,
            Invoice.tip_factura == TipFactura.PRIMITA,
            Invoice.data_emitere >= T2_START,
            Invoice.data_emitere <= T2_END,
        )
    )
    return sum(invoice.suma_totala for invoice in result.scalars().all())


async def _incasari_facturi_emise(session: AsyncSession, tenant_id: UUID) -> float:
    """Suma TUTUROR facturilor EMISE reale (chat AI cu tool calling sau formular manual)
    — nu filtrăm pe T2, ca dashboard-ul și pragul de TVA să reacționeze imediat când
    emiți o factură nouă în timpul unui demo live (fereastra de 12 luni pentru plafonul
    de TVA e oricum rulantă în realitate, nu strict per-trimestru)."""
    result = await session.execute(
        select(Invoice).where(
            Invoice.tenant_id == tenant_id, Invoice.tip_factura == TipFactura.EMISA
        )
    )
    return sum(invoice.suma_totala for invoice in result.scalars().all())


async def calculeaza_runway(session: AsyncSession, tenant_settings: TenantSettings) -> RunwayPrediction:
    """Alertă predictivă de cashflow (runway): pornind de la soldul curent introdus
    manual în Setări, proiectează zi cu zi ieșirile (facturi PRIMITE neplătite scadente
    + obligații fiscale fixe) și intrările (facturi EMISE neplătite scadente) pe
    următoarele ORIZONT_RUNWAY_ZILE zile, ca să anunțe din timp prima zi în care soldul
    proiectat ar deveni negativ — „Șefu, pe data de X rămâi pe zero lei”."""
    azi = date.today()
    orizont_final = azi + timedelta(days=ORIZONT_RUNWAY_ZILE)

    miscari: list[MiscareCashflow] = []

    facturi_primite = (
        await session.execute(
            select(Invoice).where(
                Invoice.tenant_id == tenant_settings.tenant_id,
                Invoice.tip_factura == TipFactura.PRIMITA,
                Invoice.status_plata != StatusPlata.PLATIT,
                Invoice.data_scadenta.is_not(None),
                Invoice.data_scadenta >= azi,
                Invoice.data_scadenta <= orizont_final,
            )
        )
    ).scalars().all()
    for factura in facturi_primite:
        miscari.append(
            MiscareCashflow(
                data=factura.data_scadenta,
                titlu=f"Factură {factura.nume_furnizor} ({factura.numar_factura})",
                suma_ron=-factura.suma_totala,
            )
        )

    facturi_emise = (
        await session.execute(
            select(Invoice).where(
                Invoice.tenant_id == tenant_settings.tenant_id,
                Invoice.tip_factura == TipFactura.EMISA,
                Invoice.status_plata != StatusPlata.PLATIT,
                Invoice.data_scadenta.is_not(None),
                Invoice.data_scadenta >= azi,
                Invoice.data_scadenta <= orizont_final,
            )
        )
    ).scalars().all()
    for factura in facturi_emise:
        miscari.append(
            MiscareCashflow(
                data=factura.data_scadenta,
                titlu=f"Încasare {factura.nume_client or 'client'} ({factura.numar_factura})",
                suma_ron=factura.suma_totala,
            )
        )

    for eveniment in _evenimente_fixe():
        if azi <= eveniment.data <= orizont_final and eveniment.suma_estimata_ron:
            miscari.append(
                MiscareCashflow(
                    data=eveniment.data, titlu=eveniment.titlu, suma_ron=-eveniment.suma_estimata_ron
                )
            )

    miscari.sort(key=lambda m: m.data)

    sold_proiectat = tenant_settings.sold_curent_ron
    prima_zi_pe_zero: Optional[date] = None
    minim_atins = sold_proiectat
    for miscare in miscari:
        sold_proiectat += miscare.suma_ron
        if sold_proiectat < minim_atins:
            minim_atins = sold_proiectat
        if sold_proiectat < 0 and prima_zi_pe_zero is None:
            prima_zi_pe_zero = miscare.data

    suma_necesara = round(max(-minim_atins, 0.0), 2)

    if prima_zi_pe_zero is not None:
        status: Literal["ok", "risc"] = "risc"
        mesaj = (
            f"Șefu, pe data de {prima_zi_pe_zero.strftime('%d.%m.%Y')} rămâi pe zero lei — "
            f"ai nevoie de încasări suplimentare de {suma_necesara:.2f} RON până atunci."
        )
    else:
        status = "ok"
        mesaj = f"Cashflow sănătos pe următoarele {ORIZONT_RUNWAY_ZILE} zile — soldul minim proiectat rămâne pozitiv."

    return RunwayPrediction(
        sold_curent_ron=tenant_settings.sold_curent_ron,
        orizont_zile=ORIZONT_RUNWAY_ZILE,
        miscari=miscari,
        prima_zi_pe_zero=prima_zi_pe_zero,
        suma_necesara_ron=suma_necesara,
        status=status,
        mesaj=mesaj,
    )


async def calculeaza_analytics(
    session: AsyncSession, tenant_settings: TenantSettings
) -> CalendarAnalytics:
    incasari_emise = await _incasari_facturi_emise(session, tenant_settings.tenant_id)
    incasari_t2 = tenant_settings.incasari_t2_ron + incasari_emise
    cheltuieli_t2 = await _cheltuieli_t2(session, tenant_settings.tenant_id)

    suma_impozit_q2 = round(incasari_t2 * COTA_IMPOZIT_MICRO_PROCENT / 100, 2)

    profit_brut_t2 = max(incasari_t2 - cheltuieli_t2, 0.0)
    impozit_dividende = round(profit_brut_t2 * COTA_IMPOZIT_DIVIDENDE_PROCENT / 100, 2)
    profit_net_disponibil = round(profit_brut_t2 - impozit_dividende, 2)

    procent_atins = round(incasari_t2 / PRAG_TVA_LEGAL_RON * 100, 2)
    if incasari_t2 >= PRAG_TVA_LEGAL_RON:
        status_tva: Literal["ok", "avertizare", "depasit"] = "depasit"
    elif procent_atins >= PRAG_TVA_AVERTIZARE_PROCENT:
        status_tva = "avertizare"
    else:
        status_tva = "ok"

    evenimente = _evenimente_fixe()
    for eveniment in evenimente:
        if eveniment.tip == "cumulat_critic":
            eveniment.suma_estimata_ron = suma_impozit_q2

    runway = await calculeaza_runway(session, tenant_settings)

    return CalendarAnalytics(
        data_referinta=date.today(),
        evenimente=evenimente,
        impozit_trimestrial_q2=ImpozitTrimestrial(
            incasari_t2_ron=incasari_t2,
            cota_procent=COTA_IMPOZIT_MICRO_PROCENT,
            suma_datorata_ron=suma_impozit_q2,
            data_scadenta=date(2026, 7, 25),
        ),
        bilant_dividende_t2=BilantDividende(
            incasari_t2_ron=incasari_t2,
            cheltuieli_t2_ron=round(cheltuieli_t2, 2),
            profit_brut_t2_ron=round(profit_brut_t2, 2),
            impozit_dividende_ron=impozit_dividende,
            profit_net_disponibil_dividende_ron=profit_net_disponibil,
        ),
        prag_tva=PragTva(
            plafon_legal_ron=PRAG_TVA_LEGAL_RON,
            incasari_curente_ron=incasari_t2,
            procent_atins=procent_atins,
            status=status_tva,
            diferenta_pana_la_prag_ron=round(max(PRAG_TVA_LEGAL_RON - incasari_t2, 0.0), 2),
        ),
        runway=runway,
    )


class CheltuialaCategorie(BaseModel):
    categorie: str
    suma_totala_ron: float
    numar_facturi: int


async def calculeaza_cheltuieli_pe_categorie(
    session: AsyncSession, tenant_id: UUID
) -> list[CheltuialaCategorie]:
    """Agregă facturile PRIMITE din ultimele CHELTUIELI_CATEGORIE_ZILE zile pe
    categoria de cheltuială dedusă automat de AI la extragere — widget pentru
    dashboard, ca să vezi rapid unde se duc banii firmei."""
    prag = date.today() - timedelta(days=CHELTUIELI_CATEGORIE_ZILE)
    result = await session.execute(
        select(Invoice).where(
            Invoice.tenant_id == tenant_id,
            Invoice.tip_factura == TipFactura.PRIMITA,
            Invoice.data_emitere >= prag,
        )
    )

    agregat: dict[str, list[float]] = defaultdict(lambda: [0.0, 0])
    for invoice in result.scalars().all():
        categorie = invoice.categorie_cheltuiala or "altele"
        agregat[categorie][0] += invoice.suma_totala
        agregat[categorie][1] += 1

    return sorted(
        (
            CheltuialaCategorie(categorie=cat, suma_totala_ron=round(suma, 2), numar_facturi=int(nr))
            for cat, (suma, nr) in agregat.items()
        ),
        key=lambda item: item.suma_totala_ron,
        reverse=True,
    )


class SimulareOptimizareFiscala(BaseModel):
    profit_brut_actual_ron: float
    impozit_dividende_actual_ron: float
    suma_achizitie_simulata_ron: float
    profit_brut_simulat_ron: float
    impozit_dividende_simulat_ron: float
    economie_ron: float
    mesaj: str


async def simuleaza_optimizare_fiscala(
    session: AsyncSession, tenant_settings: TenantSettings, suma_achizitie_ron: float
) -> SimulareOptimizareFiscala:
    """Simulator optimizare fiscală: arată impactul unei achiziții deductibile
    ipotetice (stoc, echipamente, servicii) asupra impozitului pe dividende (8%) —
    NU asupra impozitului pe venitul micro (1%/3%), care se calculează pe încasări
    brute, nu pe profit, deci nu e afectat de cheltuieli deductibile suplimentare.
    Doar profitul (și implicit dividendele disponibile) scade cu suma cheltuită."""
    incasari_emise = await _incasari_facturi_emise(session, tenant_settings.tenant_id)
    incasari_t2 = tenant_settings.incasari_t2_ron + incasari_emise
    cheltuieli_t2 = await _cheltuieli_t2(session, tenant_settings.tenant_id)

    profit_actual = max(incasari_t2 - cheltuieli_t2, 0.0)
    impozit_actual = round(profit_actual * COTA_IMPOZIT_DIVIDENDE_PROCENT / 100, 2)

    profit_simulat = max(incasari_t2 - cheltuieli_t2 - suma_achizitie_ron, 0.0)
    impozit_simulat = round(profit_simulat * COTA_IMPOZIT_DIVIDENDE_PROCENT / 100, 2)

    economie = round(impozit_actual - impozit_simulat, 2)

    return SimulareOptimizareFiscala(
        profit_brut_actual_ron=round(profit_actual, 2),
        impozit_dividende_actual_ron=impozit_actual,
        suma_achizitie_simulata_ron=round(suma_achizitie_ron, 2),
        profit_brut_simulat_ron=round(profit_simulat, 2),
        impozit_dividende_simulat_ron=impozit_simulat,
        economie_ron=economie,
        mesaj=(
            f"O achiziție deductibilă de {suma_achizitie_ron:.2f} RON reduce impozitul pe "
            f"dividende cu {economie:.2f} RON (de la {impozit_actual:.2f} la {impozit_simulat:.2f} RON). "
            "Nu afectează impozitul pe venitul microîntreprinderii (calculat pe încasări, nu pe profit)."
        ),
    )
