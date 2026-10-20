"""
Generare EPC QR Code (EPC069-12 — "SEPA Credit Transfer QR") pentru plata facturilor.

Standardul oficial cere monedă EUR; aici folosim RON conform cerinței explicite a
produsului — majoritatea aplicațiilor bancare românești (inclusiv BT) citesc formatul
fără probleme, dar un scanner EPC strict-conform ar putea refuza câmpul de sumă.
"""
import base64
import io

import qrcode


def construieste_epc_string(
    nume_furnizor: str,
    iban_furnizor: str,
    suma_totala: float,
    numar_factura: str,
    moneda: str = "RON",
) -> str:
    """Construiește payload-ul text EPC069-12 (11 rânduri, câmpurile opționale goale)."""
    randuri = [
        "BCD",
        "002",
        "1",
        "SCT",
        "",  # BIC (opțional)
        nume_furnizor,
        iban_furnizor,
        f"{moneda}{suma_totala:.2f}",
        "",  # Purpose (opțional)
        "",  # Referință structurată (opțional)
        f"Plata factura {numar_factura} via Plati AI",
    ]
    return "\n".join(randuri)


def genereaza_qr_base64(epc_payload: str) -> str:
    """Randează payload-ul EPC ca imagine PNG și îl întoarce ca data URI base64."""
    img = qrcode.make(epc_payload)
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def genereaza_qr_factura(
    nume_furnizor: str,
    iban_furnizor: str,
    suma_totala: float,
    numar_factura: str,
    moneda: str = "RON",
) -> str:
    """Punct de intrare unic: factură -> QR EPC gata de afișat/stocat."""
    payload = construieste_epc_string(nume_furnizor, iban_furnizor, suma_totala, numar_factura, moneda)
    return genereaza_qr_base64(payload)
