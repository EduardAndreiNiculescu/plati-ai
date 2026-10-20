"""
Seed de date demo REALE, în Postgres — 20 facturi din viața unui SRL românesc,
plasate în Iulie-August 2026, ca dashboard-ul, tabelul de facturi și Smart Cashflow
Calendar să aibă conținut real din prima secundă (nu doar mock în frontend).

Rulare (din rădăcina proiectului plati-ai):
  python -m scripts.seed_demo_data

Idempotent: șterge facturile existente ale tenant-ului de test înainte de a insera
setul nou, ca să poți rula scriptul de câte ori vrei fără duplicate.
"""
import asyncio
from datetime import date

from sqlmodel import delete, select

from database import async_session_factory, init_db
from models import Invoice, StatusPlata, Tenant, TenantSettings

FACTURI_DEMO = [
    dict(
        nume_furnizor="Dedeman SRL", cui_furnizor="RO2451470",
        iban_furnizor="RO49BTRL01201205N03601XX", numar_factura="DED-778241",
        suma_totala=1500.0, tva=239.5, data_emitere=date(2026, 7, 3),
        data_scadenta=date(2026, 7, 17), status_plata=StatusPlata.PLATIT,
    ),
    dict(
        nume_furnizor="Dedeman SRL", cui_furnizor="RO2451470",
        iban_furnizor="RO49BTRL01201205N03601XX", numar_factura="DED-781102",
        suma_totala=890.0, tva=142.1, data_emitere=date(2026, 7, 18),
        data_scadenta=date(2026, 8, 1), status_plata=StatusPlata.NEPLATIT,
    ),
    dict(
        nume_furnizor="Digi Romania SA", cui_furnizor="RO4322077",
        iban_furnizor="RO34BTRL01301205N03607XX", numar_factura="DIGI-773310",
        suma_totala=189.9, tva=30.3, data_emitere=date(2026, 7, 5),
        data_scadenta=date(2026, 7, 19), status_plata=StatusPlata.PLATIT,
    ),
    dict(
        nume_furnizor="Digi Romania SA", cui_furnizor="RO4322077",
        iban_furnizor="RO34BTRL01301205N03607XX", numar_factura="DIGI-781890",
        suma_totala=145.5, tva=23.2, data_emitere=date(2026, 8, 5),
        data_scadenta=date(2026, 8, 19), status_plata=StatusPlata.NEPLATIT,
    ),
    dict(
        nume_furnizor="eMAG SA", cui_furnizor="RO16345720",
        iban_furnizor="RO23BTRL01301205N03606XX", numar_factura="EMAG-5528817",
        suma_totala=2340.0, tva=373.4, data_emitere=date(2026, 7, 8),
        data_scadenta=date(2026, 7, 22), status_plata=StatusPlata.PLATIT,
    ),
    dict(
        nume_furnizor="Vodafone Romania SA", cui_furnizor="RO14213103",
        iban_furnizor="RO55BTRL01301205N03603XX", numar_factura="VDF-9982341",
        suma_totala=612.0, tva=97.7, data_emitere=date(2026, 7, 7),
        data_scadenta=date(2026, 7, 21), status_plata=StatusPlata.PLATIT,
    ),
    dict(
        nume_furnizor="Orange Romania SA", cui_furnizor="RO9010203",
        iban_furnizor="RO12BTRL01301205N03602XX", numar_factura="ORG-4481290",
        suma_totala=458.5, tva=73.2, data_emitere=date(2026, 8, 3),
        data_scadenta=date(2026, 8, 17), status_plata=StatusPlata.IN_ASTEPTARE_APROBARE_BT,
    ),
    dict(
        nume_furnizor="Enel Energie Muntenia SA", cui_furnizor="RO13267221",
        iban_furnizor="RO66BTRL01301205N03604XX", numar_factura="ENL-2205567",
        suma_totala=1245.3, tva=198.7, data_emitere=date(2026, 7, 12),
        data_scadenta=date(2026, 7, 27), status_plata=StatusPlata.PLATIT,
    ),
    dict(
        nume_furnizor="ANAF - D112 Declarație Contribuții Salarii", cui_furnizor="16031008",
        iban_furnizor="RO46TREZ7005069XXX012345", numar_factura="D112-2026-07",
        suma_totala=5350.0, tva=0.0, data_emitere=date(2026, 7, 25),
        data_scadenta=date(2026, 7, 25), status_plata=StatusPlata.IN_ASTEPTARE_APROBARE_BT,
    ),
    dict(
        nume_furnizor="ANAF - D300 Decont TVA", cui_furnizor="16031008",
        iban_furnizor="RO46TREZ7005069XXX012345", numar_factura="D300-2026-07",
        suma_totala=7100.0, tva=0.0, data_emitere=date(2026, 7, 25),
        data_scadenta=date(2026, 7, 25), status_plata=StatusPlata.NEPLATIT,
    ),
    dict(
        nume_furnizor="ANAF - Impozit Microîntreprindere Q2", cui_furnizor="16031008",
        iban_furnizor="RO46TREZ7005069XXX012345", numar_factura="IMPQ2-2026",
        suma_totala=2650.0, tva=0.0, data_emitere=date(2026, 7, 25),
        data_scadenta=date(2026, 7, 25), status_plata=StatusPlata.NEPLATIT,
    ),
    dict(
        nume_furnizor="Salarii Angajați - Statul de Plată", cui_furnizor="RO12345678",
        iban_furnizor="RO67BTRL01301205N03610XX", numar_factura="SAL-2026-07",
        suma_totala=28500.0, tva=0.0, data_emitere=date(2026, 7, 10),
        data_scadenta=date(2026, 7, 10), status_plata=StatusPlata.PLATIT,
    ),
    dict(
        nume_furnizor="Salarii Angajați - Statul de Plată", cui_furnizor="RO12345678",
        iban_furnizor="RO67BTRL01301205N03610XX", numar_factura="SAL-2026-08",
        suma_totala=29200.0, tva=0.0, data_emitere=date(2026, 8, 10),
        data_scadenta=date(2026, 8, 10), status_plata=StatusPlata.NEPLATIT,
    ),
    dict(
        nume_furnizor="Fan Courier Express SRL", cui_furnizor="RO14562224",
        iban_furnizor="RO77BTRL01301205N03605XX", numar_factura="FAN-6631298",
        suma_totala=340.0, tva=54.3, data_emitere=date(2026, 7, 15),
        data_scadenta=date(2026, 7, 29), status_plata=StatusPlata.PLATIT,
    ),
    dict(
        nume_furnizor="Metro Cash & Carry Romania SRL", cui_furnizor="RO7591913",
        iban_furnizor="RO56BTRL01301205N03609XX", numar_factura="MTR-4471209",
        suma_totala=1120.75, tva=178.9, data_emitere=date(2026, 7, 14),
        data_scadenta=date(2026, 7, 28), status_plata=StatusPlata.PLATIT,
    ),
    dict(
        nume_furnizor="Agenția Kaizen Digital SRL", cui_furnizor="RO38221190",
        iban_furnizor="RO78BTRL01301205N03611XX", numar_factura="KZD-330187",
        suma_totala=4500.0, tva=718.5, data_emitere=date(2026, 7, 16),
        data_scadenta=date(2026, 7, 30), status_plata=StatusPlata.PLATIT,
    ),
    dict(
        nume_furnizor="Global Vision Real Estate SRL", cui_furnizor="RO29881027",
        iban_furnizor="RO89BTRL01301205N03612XX", numar_factura="GVR-2026-07",
        suma_totala=6800.0, tva=0.0, data_emitere=date(2026, 7, 1),
        data_scadenta=date(2026, 7, 8), status_plata=StatusPlata.NEPLATIT,
    ),
    dict(
        nume_furnizor="Global Vision Real Estate SRL", cui_furnizor="RO29881027",
        iban_furnizor="RO89BTRL01301205N03612XX", numar_factura="GVR-2026-08",
        suma_totala=6800.0, tva=0.0, data_emitere=date(2026, 8, 1),
        data_scadenta=date(2026, 8, 8), status_plata=StatusPlata.NEPLATIT,
    ),
    dict(
        nume_furnizor="Cabinet Expert Contabil Popescu & Asociații", cui_furnizor="RO21456789",
        iban_furnizor="RO01BTRL01301205N03614XX", numar_factura="CEC-556621",
        suma_totala=1500.0, tva=239.5, data_emitere=date(2026, 8, 4),
        data_scadenta=date(2026, 8, 20), status_plata=StatusPlata.IN_ASTEPTARE_APROBARE_BT,
    ),
    dict(
        nume_furnizor="Allianz Țiriac Asigurări SA", cui_furnizor="RO7403305",
        iban_furnizor="RO12BTRL01301205N03615XX", numar_factura="ATZ-887214",
        suma_totala=2150.0, tva=0.0, data_emitere=date(2026, 7, 9),
        data_scadenta=date(2026, 7, 23), status_plata=StatusPlata.PLATIT,
    ),
]


async def main() -> None:
    await init_db()
    async with async_session_factory() as session:
        tenant = (await session.execute(select(Tenant))).scalars().first()
        if tenant is None:
            print("Niciun tenant găsit — rulează întâi `python -m scripts.seed_tenant`.")
            return

        tenant_settings = (
            await session.execute(
                select(TenantSettings).where(TenantSettings.tenant_id == tenant.id)
            )
        ).scalars().first()
        if tenant_settings is not None and tenant_settings.incasari_t2_ron != 265_000.0:
            tenant_settings.incasari_t2_ron = 265_000.0
            session.add(tenant_settings)

        # Idempotent: curăță facturile existente ale acestui tenant înainte de reseed.
        await session.execute(delete(Invoice).where(Invoice.tenant_id == tenant.id))
        await session.commit()

        for date_factura in FACTURI_DEMO:
            session.add(Invoice(tenant_id=tenant.id, **date_factura))

        await session.commit()
        print(f"Am inserat {len(FACTURI_DEMO)} facturi demo pentru tenant-ul '{tenant.nume_firma}'.")
        print("Prag TVA setat la 265.000 RON din 300.000 RON (avertizare activă).")


if __name__ == "__main__":
    asyncio.run(main())
