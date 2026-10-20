export type TipDetectat =
  | 'factura_pdf'
  | 'factura_imagine'
  | 'voce'
  | 'text'
  | 'factura'
  | 'task'
  | 'irelevant'
  | 'eroare'
  | 'gol'
  | 'necunoscut'

export type SursaDebug = 'twilio_whatsapp' | 'iphone_shortcut'

export type DebugLogEntry = {
  id: string
  primit_la: string
  sursa: SursaDebug
  from_number: string
  body: string | null
  num_media: number
  media_url: string | null
  media_content_type: string | null
  tip_detectat: TipDetectat
  text_transcris: string | null
  succes: boolean
  mesaj_confirmare: string | null
  eroare: string | null
  durata_ms: number | null
}
