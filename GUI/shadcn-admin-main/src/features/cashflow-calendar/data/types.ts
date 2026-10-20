export type SeveritateEveniment = 'critic' | 'important' | 'atentie'

export type EvenimentFiscal = {
  data: string
  titlu: string
  tip: string
  severitate: SeveritateEveniment
  suma_estimata_ron: number | null
}

export type ImpozitTrimestrial = {
  incasari_t2_ron: number
  cota_procent: number
  suma_datorata_ron: number
  data_scadenta: string
}

export type BilantDividende = {
  incasari_t2_ron: number
  cheltuieli_t2_ron: number
  profit_brut_t2_ron: number
  impozit_dividende_ron: number
  profit_net_disponibil_dividende_ron: number
}

export type StatusPragTva = 'ok' | 'avertizare' | 'depasit'

export type PragTva = {
  plafon_legal_ron: number
  incasari_curente_ron: number
  procent_atins: number
  status: StatusPragTva
  diferenta_pana_la_prag_ron: number
}

export type MiscareCashflow = {
  data: string
  titlu: string
  suma_ron: number
}

export type StatusRunway = 'ok' | 'risc'

export type RunwayPrediction = {
  sold_curent_ron: number
  orizont_zile: number
  miscari: MiscareCashflow[]
  prima_zi_pe_zero: string | null
  suma_necesara_ron: number
  status: StatusRunway
  mesaj: string
}

export type CalendarAnalytics = {
  data_referinta: string
  evenimente: EvenimentFiscal[]
  impozit_trimestrial_q2: ImpozitTrimestrial
  bilant_dividende_t2: BilantDividende
  prag_tva: PragTva
  runway: RunwayPrediction
}
