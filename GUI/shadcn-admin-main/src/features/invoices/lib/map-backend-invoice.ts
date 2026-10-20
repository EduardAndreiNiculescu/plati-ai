import { type Invoice, type StatusPlata, type TipFactura } from '../data/invoices'

// Forma exactă întoarsă de backend-ul FastAPI (models.Invoice, câmpuri snake_case) —
// vezi POST /api/v1/extract-invoice și POST /api/v1/create-invoice din plati-ai/main.py.
export type BackendInvoice = {
  id: string
  nume_furnizor: string
  cui_furnizor: string | null
  iban_furnizor: string | null
  nume_client: string | null
  numar_factura: string
  suma_totala: number
  moneda: string
  data_emitere: string
  data_scadenta: string | null
  status_plata: string
  qr_code_base64: string | null
  sursa_whatsapp_message_id: string | null
  tip_factura: string
  telefon_client: string | null
  categorie_cheltuiala: string | null
  deductibility_pct: number | null
}

function mapareStatusPlata(status: string): StatusPlata {
  switch (status) {
    case 'platit':
      return 'Platit'
    case 'in_asteptare_aprobare_bt':
      return 'In asteptare aprobare BT'
    default:
      return 'Neplatit'
  }
}

function mapareTipFactura(tip: string): TipFactura {
  return tip === 'emisa' ? 'Emisa' : 'Primita'
}

export function mapareFacturaBackend(factura: BackendInvoice): Invoice {
  const tipFactura = mapareTipFactura(factura.tip_factura)
  return {
    id: factura.id,
    numarFactura: factura.numar_factura,
    furnizor: factura.nume_furnizor,
    cuiFurnizor: factura.cui_furnizor ?? '—',
    ibanFurnizor: factura.iban_furnizor,
    sumaTotala: factura.suma_totala,
    dataEmitere: factura.data_emitere,
    dataScadenta: factura.data_scadenta ?? factura.data_emitere,
    sursaIngestie:
      tipFactura === 'Emisa'
        ? 'Upload Manual'
        : factura.sursa_whatsapp_message_id
          ? 'WhatsApp Bot'
          : 'Upload Manual',
    statusPlata: mapareStatusPlata(factura.status_plata),
    qrCodeBase64: factura.qr_code_base64,
    tipFactura,
    numeClient: factura.nume_client,
    telefonClient: factura.telefon_client,
    categorieCheltuiala: factura.categorie_cheltuiala,
    deductibilityPct: factura.deductibility_pct,
  }
}
