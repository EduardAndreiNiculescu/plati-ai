import QRCode from 'qrcode'

/**
 * Generare EPC QR Code (EPC069-12 — "SEPA Credit Transfer QR"), client-side.
 * Oglindă exactă a services/qr.py din backend — folosită pentru facturile din
 * setul demo (mock) care nu au trecut prin extract-invoice și deci nu au un QR
 * generat deja de Gemini pe server.
 */
function construiesteEpcString(
  numeFurnizor: string,
  ibanFurnizor: string,
  sumaTotala: number,
  numarFactura: string,
  moneda = 'RON'
): string {
  const randuri = [
    'BCD',
    '002',
    '1',
    'SCT',
    '', // BIC (opțional)
    numeFurnizor,
    ibanFurnizor,
    `${moneda}${sumaTotala.toFixed(2)}`,
    '', // Purpose (opțional)
    '', // Referință structurată (opțional)
    `Plata factura ${numarFactura} via Plati AI`,
  ]
  return randuri.join('\n')
}

export async function genereazaQrFactura(
  numeFurnizor: string,
  ibanFurnizor: string,
  sumaTotala: number,
  numarFactura: string,
  moneda = 'RON'
): Promise<string> {
  const payload = construiesteEpcString(numeFurnizor, ibanFurnizor, sumaTotala, numarFactura, moneda)
  return QRCode.toDataURL(payload, { margin: 1, width: 320 })
}
