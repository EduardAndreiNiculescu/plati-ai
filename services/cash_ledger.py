"""
Registrul de Casă virtual — mișcări de numerar raportate prin WhatsApp (voce/text),
ex: „Am plătit 80 de lei din casă pentru curier" -> plată de 80 RON, descriere „curier".
"""
import uuid

from pydantic import BaseModel
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from models import CashLedger, TipMiscareCasa


class RezultatComandaCasa(BaseModel):
    miscare_id: uuid.UUID
    tip: TipMiscareCasa
    suma_ron: float
    descriere: str | None
    sold_casa_ron: float
    mesaj: str


async def calculeaza_sold_casa(session: AsyncSession, tenant_id: uuid.UUID) -> float:
    """Soldul curent = suma încasărilor minus suma plăților — calculat mereu live
    din mișcările efective, niciodată stocat separat (elimină riscul de desincronizare)."""
    result = await session.execute(select(CashLedger).where(CashLedger.tenant_id == tenant_id))
    sold = 0.0
    for miscare in result.scalars().all():
        sold += miscare.suma_ron if miscare.tip == TipMiscareCasa.INCASARE else -miscare.suma_ron
    return round(sold, 2)


async def proceseaza_comanda_casa(
    session: AsyncSession,
    tenant_id: uuid.UUID,
    suma_ron: float,
    tip: TipMiscareCasa,
    descriere: str | None,
    sursa: str = "text",
) -> RezultatComandaCasa:
    """Handler central pentru o comandă de casă parsată din voce/text — inserează
    mișcarea și întoarce soldul actualizat al registrului de casă virtual."""
    miscare = CashLedger(
        tenant_id=tenant_id,
        tip=tip,
        suma_ron=abs(suma_ron),
        descriere=descriere,
        sursa=sursa,
    )
    session.add(miscare)
    await session.commit()
    await session.refresh(miscare)

    sold = await calculeaza_sold_casa(session, tenant_id)
    verb = "încasat" if tip == TipMiscareCasa.INCASARE else "plătit"
    mesaj = (
        f"✅ Am notat: {verb} {abs(suma_ron):.2f} RON"
        f"{f' ({descriere})' if descriere else ''}. Sold casă: {sold:.2f} RON."
    )

    return RezultatComandaCasa(
        miscare_id=miscare.id,
        tip=tip,
        suma_ron=miscare.suma_ron,
        descriere=descriere,
        sold_casa_ron=sold,
        mesaj=mesaj,
    )
