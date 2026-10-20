export type SursaIngestie = 'WhatsApp Bot' | 'Email Direct' | 'Upload Manual'

export type StatusPlata =
  | 'Platit'
  | 'In asteptare aprobare BT'
  | 'Eroare ANAF'
  | 'Neplatit'

export type TipFactura = 'Primita' | 'Emisa'

export type Invoice = {
  id: string
  numarFactura: string
  furnizor: string
  cuiFurnizor: string
  ibanFurnizor: string | null
  sumaTotala: number
  dataEmitere: string
  dataScadenta: string
  sursaIngestie: SursaIngestie
  statusPlata: StatusPlata
  // Prezent doar pentru facturile încărcate real prin backend (Gemini + QR generat
  // server-side). Facturile mock nu au acest câmp — QR-ul lor se generează client-side,
  // la cerere, în epc-qr.ts.
  qrCodeBase64?: string | null
  // Facturi EMISE (Invoice Factory): 'furnizor' de mai sus e firma noastră (beneficiarul
  // QR-ului), iar numeClient ține clientul facturat. Mock-urile sunt toate 'Primita'.
  tipFactura?: TipFactura
  numeClient?: string | null
  // Telefon WhatsApp al clientului (doar facturi Emisa) — folosit de butonul de
  // recuperare creanțe 1-Tap.
  telefonClient?: string | null
  // Categorie de cheltuială dedusă automat de AI (doar facturi Primita).
  categorieCheltuiala?: string | null
  // Deductibilitate cheltuială: 50 sau 100 (%). null = „în așteptare confirmare” —
  // implicit pentru combustibil, până userul confirmă (pe WhatsApp cu „50”/„100” sau
  // direct din tabel). Prezent doar pentru facturi Primita încărcate prin backend.
  deductibilityPct?: number | null
}

// Date ultra-realiste pentru demo: facturi tipice ale unui SRL românesc, plasate
// în jurul datei curente (iunie - iulie 2026) astfel încât tabelul și dashboard-ul
// să pară "vii" în timpul unei prezentări live.
export const invoices: Invoice[] = [
  {
    id: 'INV-001',
    numarFactura: 'DED-778241',
    furnizor: 'Dedeman SRL',
    cuiFurnizor: 'RO2451470',
    ibanFurnizor: 'RO49BTRL01201205N03601XX',
    sumaTotala: 1500,
    dataEmitere: '2026-06-10',
    dataScadenta: '2026-06-24',
    sursaIngestie: 'WhatsApp Bot',
    statusPlata: 'Platit',
  },
  {
    id: 'INV-002',
    numarFactura: 'DED-779965',
    furnizor: 'Dedeman SRL',
    cuiFurnizor: 'RO2451470',
    ibanFurnizor: 'RO49BTRL01201205N03601XX',
    sumaTotala: 1300,
    dataEmitere: '2026-06-18',
    dataScadenta: '2026-07-02',
    sursaIngestie: 'WhatsApp Bot',
    statusPlata: 'Platit',
  },
  {
    id: 'INV-003',
    numarFactura: 'DED-781102',
    furnizor: 'Dedeman SRL',
    cuiFurnizor: 'RO2451470',
    ibanFurnizor: 'RO49BTRL01201205N03601XX',
    sumaTotala: 1700,
    dataEmitere: '2026-06-30',
    dataScadenta: '2026-07-14',
    sursaIngestie: 'WhatsApp Bot',
    statusPlata: 'In asteptare aprobare BT',
  },
  {
    id: 'INV-004',
    numarFactura: 'ORG-4471125',
    furnizor: 'Orange Romania SA',
    cuiFurnizor: 'RO9010203',
    ibanFurnizor: 'RO12BTRL01301205N03602XX',
    sumaTotala: 458.5,
    dataEmitere: '2026-06-05',
    dataScadenta: '2026-06-20',
    sursaIngestie: 'Email Direct',
    statusPlata: 'Platit',
  },
  {
    id: 'INV-005',
    numarFactura: 'VDF-9982341',
    furnizor: 'Vodafone Romania SA',
    cuiFurnizor: 'RO14213103',
    ibanFurnizor: 'RO55BTRL01301205N03603XX',
    sumaTotala: 612.0,
    dataEmitere: '2026-06-07',
    dataScadenta: '2026-06-21',
    sursaIngestie: 'Email Direct',
    statusPlata: 'Platit',
  },
  {
    id: 'INV-006',
    numarFactura: 'ENL-2205567',
    furnizor: 'Enel Energie Muntenia SA',
    cuiFurnizor: 'RO13267221',
    ibanFurnizor: 'RO66BTRL01301205N03604XX',
    sumaTotala: 1245.3,
    dataEmitere: '2026-06-12',
    dataScadenta: '2026-06-27',
    sursaIngestie: 'WhatsApp Bot',
    statusPlata: 'Platit',
  },
  {
    id: 'INV-007',
    numarFactura: 'FAN-6631298',
    furnizor: 'Fan Courier Express SRL',
    cuiFurnizor: 'RO14562224',
    ibanFurnizor: 'RO77BTRL01301205N03605XX',
    sumaTotala: 340.0,
    dataEmitere: '2026-06-15',
    dataScadenta: '2026-06-29',
    sursaIngestie: 'WhatsApp Bot',
    statusPlata: 'Platit',
  },
  {
    id: 'INV-008',
    numarFactura: 'TMC-118842',
    furnizor: 'Trezoreria Municipiului Craiova',
    cuiFurnizor: '4417199',
    ibanFurnizor: 'RO88TREZ2915006XXX000262',
    sumaTotala: 890.0,
    dataEmitere: '2026-06-20',
    dataScadenta: '2026-07-05',
    sursaIngestie: 'Email Direct',
    statusPlata: 'Eroare ANAF',
  },
  {
    id: 'INV-009',
    numarFactura: 'ANAF-D394',
    furnizor: 'ANAF - Administrația Județeană a Finanțelor Publice',
    cuiFurnizor: '16031008',
    ibanFurnizor: 'RO46TREZ7005069XXX012345',
    sumaTotala: 7100.0,
    dataEmitere: '2026-06-25',
    dataScadenta: '2026-07-25',
    sursaIngestie: 'Email Direct',
    statusPlata: 'Neplatit',
  },
  {
    id: 'INV-010',
    numarFactura: 'EMAG-5528817',
    furnizor: 'eMAG SA',
    cuiFurnizor: 'RO16345720',
    ibanFurnizor: 'RO23BTRL01301205N03606XX',
    sumaTotala: 2340.0,
    dataEmitere: '2026-06-08',
    dataScadenta: '2026-06-22',
    sursaIngestie: 'WhatsApp Bot',
    statusPlata: 'Platit',
  },
  {
    id: 'INV-011',
    numarFactura: 'DIGI-773310',
    furnizor: 'Digi Romania SA',
    cuiFurnizor: 'RO4322077',
    ibanFurnizor: 'RO34BTRL01301205N03607XX',
    sumaTotala: 189.9,
    dataEmitere: '2026-06-11',
    dataScadenta: '2026-06-26',
    sursaIngestie: 'Email Direct',
    statusPlata: 'Platit',
  },
  {
    id: 'INV-012',
    numarFactura: 'ROM-9012843',
    furnizor: 'Rompetrol Downstream SRL',
    cuiFurnizor: 'RO1590632',
    ibanFurnizor: 'RO45BTRL01301205N03608XX',
    sumaTotala: 980.4,
    dataEmitere: '2026-06-22',
    dataScadenta: '2026-07-06',
    sursaIngestie: 'WhatsApp Bot',
    statusPlata: 'In asteptare aprobare BT',
  },
  {
    id: 'INV-013',
    numarFactura: 'MTR-4471209',
    furnizor: 'Metro Cash & Carry Romania SRL',
    cuiFurnizor: 'RO7591913',
    ibanFurnizor: 'RO56BTRL01301205N03609XX',
    sumaTotala: 1120.75,
    dataEmitere: '2026-06-14',
    dataScadenta: '2026-06-28',
    sursaIngestie: 'WhatsApp Bot',
    statusPlata: 'Platit',
  },
  {
    id: 'INV-014',
    numarFactura: 'SAL-2026-06',
    furnizor: 'Salarii Angajați - Statul de Plată',
    cuiFurnizor: 'RO12345678',
    ibanFurnizor: 'RO67BTRL01301205N03610XX',
    sumaTotala: 28500.0,
    dataEmitere: '2026-06-28',
    dataScadenta: '2026-07-05',
    sursaIngestie: 'Email Direct',
    statusPlata: 'In asteptare aprobare BT',
  },
  {
    id: 'INV-015',
    numarFactura: 'KZD-330187',
    furnizor: 'Agenția Kaizen Digital SRL',
    cuiFurnizor: 'RO38221190',
    ibanFurnizor: 'RO78BTRL01301205N03611XX',
    sumaTotala: 4500.0,
    dataEmitere: '2026-06-16',
    dataScadenta: '2026-06-30',
    sursaIngestie: 'WhatsApp Bot',
    statusPlata: 'Platit',
  },
  {
    id: 'INV-016',
    numarFactura: 'GVR-2026-07',
    furnizor: 'Global Vision Real Estate SRL',
    cuiFurnizor: 'RO29881027',
    ibanFurnizor: 'RO89BTRL01301205N03612XX',
    sumaTotala: 6800.0,
    dataEmitere: '2026-07-01',
    dataScadenta: '2026-07-08',
    sursaIngestie: 'Email Direct',
    statusPlata: 'Neplatit',
  },
  {
    id: 'INV-017',
    numarFactura: 'PAP-119923',
    furnizor: 'Depozitul de Papetărie SRL',
    cuiFurnizor: 'RO18823456',
    ibanFurnizor: 'RO90BTRL01301205N03613XX',
    sumaTotala: 275.4,
    dataEmitere: '2026-06-19',
    dataScadenta: '2026-07-03',
    sursaIngestie: 'WhatsApp Bot',
    statusPlata: 'Platit',
  },
  {
    id: 'INV-018',
    numarFactura: 'CEC-556621',
    furnizor: 'Cabinet Expert Contabil Popescu & Asociații',
    cuiFurnizor: 'RO21456789',
    ibanFurnizor: 'RO01BTRL01301205N03614XX',
    sumaTotala: 1500.0,
    dataEmitere: '2026-06-24',
    dataScadenta: '2026-07-10',
    sursaIngestie: 'Email Direct',
    statusPlata: 'In asteptare aprobare BT',
  },
  {
    id: 'INV-019',
    numarFactura: 'ATZ-887214',
    furnizor: 'Allianz Țiriac Asigurări SA',
    cuiFurnizor: 'RO7403305',
    ibanFurnizor: 'RO12BTRL01301205N03615XX',
    sumaTotala: 2150.0,
    dataEmitere: '2026-06-09',
    dataScadenta: '2026-06-23',
    sursaIngestie: 'Email Direct',
    statusPlata: 'Platit',
  },
  {
    id: 'INV-020',
    numarFactura: 'SMD-773321',
    furnizor: 'Sameday Courier SRL',
    cuiFurnizor: 'RO30886728',
    ibanFurnizor: 'RO23BTRL01301205N03616XX',
    sumaTotala: 210.0,
    dataEmitere: '2026-06-21',
    dataScadenta: '2026-07-05',
    sursaIngestie: 'WhatsApp Bot',
    statusPlata: 'Neplatit',
  },
  {
    id: 'INV-021',
    numarFactura: 'RHO-441982',
    furnizor: 'RoHost SRL',
    cuiFurnizor: 'RO25671234',
    ibanFurnizor: 'RO34BTRL01301205N03617XX',
    sumaTotala: 890.0,
    dataEmitere: '2026-06-13',
    dataScadenta: '2026-06-27',
    sursaIngestie: 'Email Direct',
    statusPlata: 'Platit',
  },
  {
    id: 'INV-022',
    numarFactura: 'SSM-220156',
    furnizor: 'Cabinet SSM Sigur Total SRL',
    cuiFurnizor: 'RO27891234',
    ibanFurnizor: 'RO45BTRL01301205N03618XX',
    sumaTotala: 450.0,
    dataEmitere: '2026-06-17',
    dataScadenta: '2026-07-01',
    sursaIngestie: 'WhatsApp Bot',
    statusPlata: 'Platit',
  },
  {
    id: 'INV-023',
    numarFactura: 'CAO-990211',
    furnizor: 'Compania de Apă Oltenia SA',
    cuiFurnizor: 'RO14459840',
    ibanFurnizor: 'RO56BTRL01301205N03619XX',
    sumaTotala: 312.6,
    dataEmitere: '2026-06-26',
    dataScadenta: '2026-07-10',
    sursaIngestie: 'WhatsApp Bot',
    statusPlata: 'In asteptare aprobare BT',
  },
  {
    id: 'INV-024',
    numarFactura: 'CPF-556783',
    furnizor: 'CleanPro Facility SRL',
    cuiFurnizor: 'RO33221190',
    ibanFurnizor: 'RO70BTRL01301205N03620XX',
    sumaTotala: 480.0,
    dataEmitere: '2026-07-01',
    dataScadenta: '2026-07-15',
    sursaIngestie: 'WhatsApp Bot',
    statusPlata: 'Neplatit',
  },
]
