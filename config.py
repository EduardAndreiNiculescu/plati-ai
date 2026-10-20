"""
Configurație centralizată a aplicației, încărcată din variabile de mediu (.env).
"""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # --- Aplicație ---
    app_name: str = "Plăți AI"
    environment: str = "development"

    # --- Bază de date (PostgreSQL, Multi-Tenant) ---
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/plati_ai"

    # --- Criptare (AES-256-GCM pentru cheile de API stocate în DB) ---
    # Cheie de 32 de octeți (256 biți), encodată base64. Generează una nouă cu:
    #   python -c "import base64, os; print(base64.b64encode(os.urandom(32)).decode())"
    encryption_key_b64: str = "CHANGE_ME_RUN_KEYGEN_COMMAND_ABOVE_AND_SET_IN_ENV"

    # --- Gemini AI (google-genai) ---
    # Presupunem că această cheie e deja disponibilă (spre deosebire de Oblio/Open Banking).
    gemini_api_key: str = "MOCK_GEMINI_KEY"
    gemini_model: str = "gemini-flash-latest"

    # --- AI provider (comută sursa pentru extracție/clasificare/chat) ---
    # "gemini" = cloud (Google, precis, folosit pt. MVP) — "ollama" rămâne disponibil ca
    # fallback local (services/ollama_client.py) pt. când vom avea nevoie de el, dar
    # modelele vision locale s-au dovedit imprecise pe date/sume (vezi test cu factura
    # reală: an inventat 2808 în loc de 2017) — nepotrivit pt. MVP-ul curent.
    ai_provider: str = "gemini"
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_vision_model: str = "qwen2.5vl:7b"
    ollama_text_model: str = "qwen2.5:7b-instruct"

    # --- Oblio ---
    # TODO(luni): când primim credențialele reale Oblio, setează OBLIO_MOCK=False.
    # Cheile per-tenant se completează criptat în TenantSettings (nu aici global).
    oblio_mock: bool = True
    oblio_api_base_url: str = "https://www.oblio.eu/api"

    # --- WhatsApp (Meta Cloud API) ---
    # TODO(luni/când e cazul): completează cu Access Token-ul de producție (permanent)
    # și Phone Number ID real din Meta Business Suite. Până atunci, WHATSAPP_MOCK=True
    # permite testarea completă a fluxului fără credențiale live.
    whatsapp_mock: bool = True
    whatsapp_verify_token: str = "plati-ai-verify-token"
    whatsapp_access_token: str = "MOCK_WHATSAPP_TOKEN"
    whatsapp_phone_number_id: str = "MOCK_PHONE_NUMBER_ID"
    whatsapp_api_version: str = "v20.0"
    whatsapp_graph_url: str = "https://graph.facebook.com"
    # Fișier PDF local folosit ca "media descărcată" cât timp WHATSAPP_MOCK=True.
    sample_invoice_path: str = "tests/sample_invoice.pdf"

    # --- Twilio WhatsApp Sandbox — mesaje REALE, de pe telefon (flux separat de
    # WhatsApp Mock de mai sus, care simulează Meta Cloud API pentru demo local). ---
    twilio_account_sid: str = "CHANGE_ME_TWILIO_ACCOUNT_SID"
    twilio_auth_token: str = "CHANGE_ME_TWILIO_AUTH_TOKEN"
    twilio_whatsapp_number: str = "+14155238886"

    # --- Ngrok — tunelul static prin care Twilio ajunge la acest backend local. ---
    ngrok_base_url: str = "https://CHANGE_ME.ngrok-free.dev"

    # --- Resend (export automat pe email către contabilă) ---
    # TODO: când primim cheia reală (resend.com, 3000 mail-uri gratis/lună), setează
    # RESEND_MOCK=False și RESEND_API_KEY în .env.
    resend_mock: bool = True
    resend_api_key: str = "MOCK_RESEND_KEY"
    resend_from_email: str = "plati-ai@resend.dev"

    # --- ANAF (demoanaf.ro) — date companii, financiare, IBAN trezorerie ---
    # ANAF_BASE_URL e configurabil: implicit lovește demoanaf.ro direct, dar poate fi
    # redirecționat către un proxy/bypasser local (ex: dacă cineva rezolvă challenge-ul
    # Cloudflare separat) fără să schimbăm o linie de cod în services/anaf_client.py.
    anaf_mock: bool = True
    anaf_base_url: str = "https://demoanaf.ro"

    # --- Stripe (placeholder pentru investitori) ---
    stripe_mock: bool = True
    stripe_secret_key: str = "MOCK_STRIPE_KEY"  # TODO: cheie reală Stripe, când decidem integrarea
    stripe_price_id_lunar: str = "MOCK_PRICE_ID"  # ID-ul planului lunar SaaS din Stripe Dashboard
    stripe_checkout_success_url: str = "http://localhost:5173/settings/billing?success=1"
    stripe_checkout_cancel_url: str = "http://localhost:5173/settings/billing?canceled=1"

    # --- Autentificare (JWT) ---
    # TODO: generează o cheie proprie în producție —
    #   python -c "import secrets; print(secrets.token_urlsafe(48))"
    jwt_secret_key: str = "CHANGE_ME_INSECURE_DEV_ONLY_JWT_SECRET"
    jwt_algoritm: str = "HS256"
    jwt_expirare_ore: int = 24 * 7  # 7 zile

    # --- Open Banking (Salt Edge — AIS + PIS, PSD2) ---
    # SALTEDGE_MOCK=True (implicit) până primim App-id + Secret reale (Client Dashboard ->
    # Applications -> API keys). Connection/Customer ID de mai jos sunt din sandbox-ul deja
    # creat manual — folosite ca fallback implicit dacă tenant-ul nu are propriile lui.
    saltedge_mock: bool = True
    saltedge_base_url: str = "https://www.saltedge.com/api/v6"
    saltedge_app_id: str = "CHANGE_ME_SALTEDGE_APP_ID"
    saltedge_secret: str = "CHANGE_ME_SALTEDGE_SECRET"
    # RSA-2048 private key (PEM) pentru semnarea request-urilor — opțional în Test,
    # obligatoriu în Live. Generează cu: openssl genrsa -out private.pem 2048
    saltedge_private_key_pem: str = ""
    saltedge_default_customer_id: str = ""
    saltedge_default_connection_id: str = ""
    # Provider real activat în sandbox (vezi CSV export din Dashboard -> Providers) —
    # Banca Transilvania e ținta reală a acestei aplicații, nu o bancă fake generică.
    saltedge_provider_code_ais: str = "bt_trans_oauth_client_ro_xf"
    # Provider PIS — confirmat manual în Dashboard (Payments -> New Payment) că BT
    # Sandbox suportă template-ul SEPA, deci folosim aceeași bancă ca la AIS.
    saltedge_provider_code_pis: str = "bt_trans_oauth_client_ro_xf"
    # URL public (ngrok) unde Salt Edge trimite callback-urile AIS/PIS.
    saltedge_callback_base_url: str = "http://localhost:8000"
    # URL-ul frontend-ului (Vite, local) — folosit DOAR pentru `return_to` (redirecționare
    # în browser-ul userului după Widget), NU pentru callback-uri. E diferit de ngrok_base_url
    # (acela tunelează backend-ul, ca Salt Edge — server extern — să ne poată contacta;
    # return_to e doar o navigare normală în același browser, n-are nevoie de tunel).
    frontend_base_url: str = "http://localhost:5173"

    # --- Cron / scadențe ---
    scadenta_alerta_ore: int = 48
    cron_interval_minute: int = 60

    # --- Whisper (transcriere vocală locală, faster-whisper) ---
    # "large-v3" pe GPU (CUDA + float16) dacă hardware-ul permite — vezi
    # services/whisper_service.py pentru detecția automată și fallback pe CPU.
    # Poți coborî la "medium" dacă VRAM-ul e insuficient sau descărcarea e prea lentă.
    whisper_model_size: str = "large-v3"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
