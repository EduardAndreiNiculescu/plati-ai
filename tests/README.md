# Fișier de test pentru fluxul WhatsApp (mock)

Pentru a testa complet fluxul "document PDF → Gemini → DB → Oblio" fără credențiale
WhatsApp reale, pune aici un fișier PDF de exemplu (o factură scanată sau un PDF simplu
generat) numit:

```
sample_invoice.pdf
```

Calea este configurabilă din `.env` prin `SAMPLE_INVOICE_PATH`. Cât timp
`WHATSAPP_MOCK=True`, `WhatsAppClient.download_media()` va citi acest fișier local
în loc să apeleze Meta Graph API.

Rulează apoi:

```
python -m scripts.test_webhook document
```
