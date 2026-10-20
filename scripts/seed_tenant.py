"""
Script de seed — creează un Tenant de test cu TenantSettings asociate, necesar
pentru testarea end-to-end a webhook-ului WhatsApp (mock).

Rulare (din rădăcina proiectului plati-ai):
  python -m scripts.seed_tenant
"""
import asyncio

from database import async_session_factory, init_db
from models import Tenant, TenantSettings, VectorFiscal
from services.crypto import encrypt


async def main() -> None:
    await init_db()
    async with async_session_factory() as session:
        tenant = Tenant(nume_firma="Firma Test SRL", cui="RO12345678")
        session.add(tenant)
        await session.commit()
        await session.refresh(tenant)

        settings_row = TenantSettings(
            tenant_id=tenant.id,
            encrypted_oblio_email=encrypt("test@firma.ro"),
            encrypted_oblio_api_key=encrypt("mock-oblio-secret-key"),
            vector_fiscal=VectorFiscal.MICRO,
            # Trebuie să corespundă cu NUMAR_TEST din scripts/test_webhook.py.
            whatsapp_phone_number="40712345678",
        )
        session.add(settings_row)
        await session.commit()

        print(f"Tenant creat: {tenant.id} — {tenant.nume_firma}")


if __name__ == "__main__":
    asyncio.run(main())
