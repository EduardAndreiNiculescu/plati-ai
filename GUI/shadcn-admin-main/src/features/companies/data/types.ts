export type TipFirma = 'profil_propriu' | 'competitor'

export type MonitoredCompany = {
  id: string
  tenant_id: string
  cui: string
  denumire: string
  nr_reg_com: string | null
  adresa: string | null
  cod_caen: string | null
  descriere_caen: string | null
  stare: string
  platitor_tva: boolean
  tip: TipFirma
  date_financiare_json: string | null
  creat_la: string
}

export type FinancialYear = {
  an: number
  cifra_afaceri_ron: number
  profit_net_ron: number
  datorii_ron: number
  numar_angajati: number
}

export type CompanySearchResult = {
  cui: string
  denumire: string
  adresa: string | null
  stare: string
}

export type StalkResponse = {
  companie: MonitoredCompany
  financiare: FinancialYear[]
}

export type TreasuryIban = {
  iban: string
  denumire_trezorerie: string
  cod_fiscal_trezorerie: string | null
}
