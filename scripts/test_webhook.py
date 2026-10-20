"""
Script de testare end-to-end (fără credențiale WhatsApp reale) — simulează payload-urile
pe care Meta le-ar trimite către /webhook/whatsapp.

Rulare (cu serverul pornit pe localhost:8000, după ce ai rulat scripts/seed_tenant.py):
  python -m scripts.test_webhook document   # simulează primirea unei facturi PDF
  python -m scripts.test_webhook text       # simulează o întrebare text (Chat AI)
"""
import sys

import httpx

BASE_URL = "http://localhost:8000"
NUMAR_TEST = "40712345678"  # trebuie să corespundă cu whatsapp_phone_number din seed_tenant.py


def _payload_document() -> dict:
    return {
        "entry": [{
            "changes": [{
                "value": {
                    "messages": [{
                        "id": "wamid.TEST_DOC_1",
                        "from": NUMAR_TEST,
                        "type": "document",
                        "document": {"id": "MEDIA_ID_MOCK_1", "filename": "factura.pdf"},
                    }]
                }
            }]
        }]
    }


def _payload_text(intrebare: str) -> dict:
    return {
        "entry": [{
            "changes": [{
                "value": {
                    "messages": [{
                        "id": "wamid.TEST_TXT_1",
                        "from": NUMAR_TEST,
                        "type": "text",
                        "text": {"body": intrebare},
                    }]
                }
            }]
        }]
    }


def main() -> None:
    mod = sys.argv[1] if len(sys.argv) > 1 else "text"
    payload = _payload_document() if mod == "document" else _payload_text("Cât am cheltuit luna asta?")

    response = httpx.post(f"{BASE_URL}/webhook/whatsapp", json=payload, timeout=60)
    print(response.status_code, response.json())


if __name__ == "__main__":
    main()
