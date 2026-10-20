"""
Scheme Pydantic v2 — folosite pentru: (1) Structured Output de la Gemini,
(2) validarea payload-urilor, (3) răspunsuri API.
"""
import enum
from datetime import date
from typing import Optional

from pydantic import BaseModel, Field


class CategorieCheltuiala(str, enum.Enum):
    COMBUSTIBIL = "combustibil"
    PROTOCOL = "protocol"
    BIROTICA = "birotica"
    UTILITATI = "utilitati"
    MARKETING = "marketing"
    SOFTWARE_ABONAMENTE = "software_abonamente"
    TRANSPORT_CAZARE = "transport_cazare"
    ALTELE = "altele"


class InvoiceExtractionSchema(BaseModel):
    """Schema STRICTĂ folosită ca `response_schema` pentru Gemini (Structured Outputs).
    Gemini este obligat să întoarcă JSON conform acestei structuri exacte.
    """

    nume_furnizor: str = Field(description="Numele complet al firmei furnizoare de pe factură")
    cui_furnizor: Optional[str] = Field(default=None, description="CUI/CIF-ul furnizorului")
    iban_furnizor: Optional[str] = Field(default=None, description="IBAN-ul furnizorului, dacă e prezent")
    numar_factura: str = Field(description="Seria și numărul facturii")
    suma_totala: float = Field(description="Suma totală de plată, cu TVA inclus")
    tva: float = Field(default=0.0, description="Valoarea TVA din factură")
    moneda: str = Field(default="RON", description="Codul monedei, ex: RON, EUR, USD")
    data_emitere: date = Field(description="Data emiterii facturii")
    data_scadenta: Optional[date] = Field(default=None, description="Data scadenței, dacă există")
    categorie_cheltuiala: CategorieCheltuiala = Field(
        default=CategorieCheltuiala.ALTELE,
        description=(
            "Categoria de cheltuială dedusă din natura furnizorului/produselor de pe "
            "factură sau bon (ex: benzinărie -> combustibil, restaurant -> protocol, "
            "papetărie -> birotica, hosting/SaaS -> software_abonamente)."
        ),
    )


class PrioritateTaskLLM(str, enum.Enum):
    URGENT = "urgent"
    MEDIU = "mediu"
    SCAZUT = "scazut"


class ExtractedTask(BaseModel):
    """Schema STRICTĂ folosită ca `response_schema` pentru Gemini — extragere de
    task-uri din mesaje vocale transcrise (faster-whisper) sau din screenshot-uri
    (SMS bancare, notificări, email-uri) trimise prin Vision.
    """

    titlu_task: str = Field(description="Titlu scurt, acționabil, al task-ului")
    context_detaliat: Optional[str] = Field(
        default=None, description="Detalii suplimentare extrase din mesaj/imagine"
    )
    data_limita: date = Field(
        description="Data limită a task-ului, calculată relativ la data de referință primită în prompt"
    )
    ora_limita: Optional[str] = Field(
        default=None, description="Ora limită, format HH:MM, dacă a fost menționată"
    )
    prioritate: PrioritateTaskLLM = Field(
        default=PrioritateTaskLLM.MEDIU,
        description="Urgent = azi/mâine sau cuvinte ca 'urgent'/'imediat'; Scăzut = fără presiune de timp",
    )


class TipContinutScreenshot(str, enum.Enum):
    FACTURA = "factura"
    TASK = "task"
    IRELEVANT = "irelevant"


class ScreenshotClassification(BaseModel):
    """Schema STRICTĂ pentru clasificarea automată a unui screenshot trimis din
    Shortcut-ul iOS (endpoint unic /api/v1/smart-screenshot): factură de plătit,
    ceva ce trebuie să devină un task/reminder, sau conținut irelevant (poză
    trimisă din greșeală, meme, etc.)."""

    tip: TipContinutScreenshot = Field(
        description=(
            "'factura' = document de plată către noi (factură, chitanță, bon fiscal) cu "
            "furnizor și sumă clare. 'task' = orice altceva acționabil: mesaj/notificare "
            "despre o întâlnire, un termen, un memento (ex: SMS bancar, chat, mail, invitație). "
            "'irelevant' = poză fără nicio informație acționabilă (peisaj, selfie, meme, "
            "screenshot gol/neclar)."
        )
    )
    motiv: str = Field(description="Justificare scurtă, o propoziție, a clasificării")


class CreateInvoiceRequest(BaseModel):
    """Payload pentru emiterea unei facturi noi — folosit atât de formularul manual
    (POST /api/v1/create-invoice), cât și de tool call-ul Gemini `create_invoice`
    declanșat automat din chat, când userul cere „emite o factură pentru...”.
    """

    client_name: str = Field(description="Numele clientului către care se emite factura")
    amount: float = Field(description="Suma totală de facturat, în RON")
    description: str = Field(description="Descrierea serviciilor/produselor facturate")
    due_date: date = Field(description="Data scadenței facturii")
    client_phone: Optional[str] = Field(
        default=None,
        description="Telefon WhatsApp al clientului (opțional) — pentru butonul de recuperare creanțe 1-Tap",
    )


class TipMiscareCasaLLM(str, enum.Enum):
    INCASARE = "incasare"
    PLATA = "plata"


class ComandaCasa(BaseModel):
    """Schema STRICTĂ pentru extragerea unei comenzi de Registru de Casă dintr-un
    mesaj vocal transcris sau text — ex: „Am plătit 80 de lei din casă pentru curier”
    -> {suma_ron: 80, tip: plata, descriere: "curier"}."""

    suma_ron: float = Field(description="Suma în RON, mereu pozitivă, indiferent de tip")
    tip: TipMiscareCasaLLM = Field(
        description="'plata' dacă banii au ieșit din casă (cumpărat, plătit), "
        "'incasare' dacă au intrat (încasat cash de la un client)"
    )
    descriere: Optional[str] = Field(
        default=None, description="Scurtă descriere a mișcării (ex: 'curier', 'materiale birou')"
    )


class WhatsAppOutboundMessage(BaseModel):
    to: str
    body: str
