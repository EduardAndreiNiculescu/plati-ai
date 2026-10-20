"""
Stripe — Payment Link simplu (facturi emise) + Checkout Session pentru abonamentul
SaaS lunar + generator de factură proprie (Plăți AI -> client), cu Mock Engine
incorporat, tiparul din services/oblio.py.
"""
import uuid

import httpx

from config import settings
from services.qr import genereaza_qr_factura

_STRIPE_API_URL = "https://api.stripe.com/v1"

# TODO: IBAN-ul real de încasare al Plăți AI SRL, când firma e înființată legal.
_IBAN_INCASARE_PLATI_AI = "RO49BTRL0000000000000000"


def genereaza_link_plata(invoice_id: str, suma: float, moneda: str) -> str:
    """FEATURE B: simulează generarea unui Payment Link Stripe.

    TODO: înlocuiește cu apel real către Stripe API (stripe.PaymentLink.create)
    folosind settings.stripe_secret_key, când integrarea Stripe e activată.
    """
    if settings.stripe_mock:
        fake_session_id = uuid.uuid4().hex[:16]
        return f"https://checkout.stripe.com/mock/{fake_session_id}?amount={suma}&currency={moneda.lower()}"
    raise NotImplementedError("Stripe real nu este încă configurat (STRIPE_MOCK=False fără implementare).")


async def creeaza_checkout_session(email_client: str) -> dict:
    """Creează o sesiune Stripe Checkout pentru abonamentul SaaS lunar (mode=subscription).
    Întoarce {"checkout_url": ..., "session_id": ..., "mock": bool}.
    """
    if settings.stripe_mock:
        fake_session_id = f"cs_test_mock_{uuid.uuid4().hex[:20]}"
        return {
            "checkout_url": f"https://checkout.stripe.com/mock/pay/{fake_session_id}",
            "session_id": fake_session_id,
            "mock": True,
        }

    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.post(
            f"{_STRIPE_API_URL}/checkout/sessions",
            auth=(settings.stripe_secret_key, ""),
            data={
                "mode": "subscription",
                "customer_email": email_client,
                "line_items[0][price]": settings.stripe_price_id_lunar,
                "line_items[0][quantity]": 1,
                "success_url": settings.stripe_checkout_success_url,
                "cancel_url": settings.stripe_checkout_cancel_url,
            },
        )
        response.raise_for_status()
        data = response.json()
        return {"checkout_url": data["url"], "session_id": data["id"], "mock": False}


def genereaza_factura_saas_html(
    numar_factura: str,
    nume_client: str,
    email_client: str,
    suma_ron: float,
    luna_facturata: str,
) -> str:
    """Generator de factură proprie (Plăți AI SaaS -> client), layout compatibil cu
    comerțul din România: serie/număr, furnizor (Plăți AI), client, defalcare TVA,
    QR de plată EPC069-12 generat cu același modul folosit pentru facturile clienților."""
    cota_tva = 19.0
    suma_fara_tva = round(suma_ron / (1 + cota_tva / 100), 2)
    valoare_tva = round(suma_ron - suma_fara_tva, 2)

    qr_base64 = genereaza_qr_factura(
        nume_furnizor="Plăți AI SRL",
        iban_furnizor=_IBAN_INCASARE_PLATI_AI,
        suma_totala=suma_ron,
        numar_factura=numar_factura,
        moneda="RON",
    )

    return f"""
    <div style="font-family:sans-serif;max-width:640px;margin:0 auto">
      <h2>Factură fiscală</h2>
      <table style="width:100%;font-size:14px;margin-bottom:16px">
        <tr><td><b>Serie/Număr:</b></td><td>{numar_factura}</td></tr>
        <tr><td><b>Luna facturată:</b></td><td>{luna_facturata}</td></tr>
      </table>
      <table style="width:100%;font-size:14px;margin-bottom:16px">
        <tr><td style="width:50%;vertical-align:top">
          <b>Furnizor</b><br>Plăți AI SRL<br>Abonament SaaS Financiar
        </td><td style="width:50%;vertical-align:top">
          <b>Client</b><br>{nume_client}<br>{email_client}
        </td></tr>
      </table>
      <table style="width:100%;border-collapse:collapse;font-size:14px" border="1" cellpadding="6">
        <thead><tr><th>Descriere</th><th>Sumă fără TVA</th><th>TVA ({cota_tva:.0f}%)</th><th>Total</th></tr></thead>
        <tbody><tr>
          <td>Abonament Plăți AI — {luna_facturata}</td>
          <td>{suma_fara_tva:.2f} RON</td>
          <td>{valoare_tva:.2f} RON</td>
          <td>{suma_ron:.2f} RON</td>
        </tr></tbody>
      </table>
      <div style="margin-top:20px;text-align:center">
        <img src="{qr_base64}" alt="QR plată" style="width:180px;height:180px" />
      </div>
    </div>
    """
