import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiClient } from '@/lib/api-client'

export type BankConnection = {
  id: string
  saltedge_customer_id: string
  saltedge_connection_id: string | null
  nume_provider: string | null
  status: 'in_asteptare' | 'activa' | 'eroare' | 'revocata'
  creat_la: string
  ultima_sincronizare: string | null
}

export type BankAccount = {
  id: string
  nume: string | null
  iban: string | null
  sold_curent: number
  moneda: string
}

export type BankTransaction = {
  id: string
  suma: number
  moneda: string
  descriere: string | null
  data_tranzactie: string
  matched_invoice_id: string | null
}

export type Payment = {
  id: string
  invoice_id: string
  suma: number
  moneda: string
  iban_creditor: string
  nume_creditor: string
  descriere: string | null
  status: 'in_asteptare' | 'procesare' | 'executata' | 'esuata'
  creat_la: string
}

export function useBankConnections() {
  return useQuery<BankConnection[]>({
    queryKey: ['bank-connections'],
    queryFn: async () => (await apiClient.get('/api/v1/bank/connections')).data,
    refetchInterval: 4000,
  })
}

export function useBankAccounts() {
  return useQuery<BankAccount[]>({
    queryKey: ['bank-accounts'],
    queryFn: async () => (await apiClient.get('/api/v1/bank/accounts')).data,
    refetchInterval: 4000,
  })
}

export function useBankTransactions() {
  return useQuery<BankTransaction[]>({
    queryKey: ['bank-transactions'],
    queryFn: async () => (await apiClient.get('/api/v1/bank/transactions')).data,
    refetchInterval: 4000,
  })
}

export function usePayments() {
  return useQuery<Payment[]>({
    queryKey: ['payments'],
    queryFn: async () => (await apiClient.get('/api/v1/payments')).data,
    refetchInterval: 4000,
  })
}

// Pornește Widget-ul Salt Edge de conectare bancă — deschide connect_url într-un tab nou.
export function useConectBank() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async () => (await apiClient.post('/api/v1/bank/connect')).data as { connect_url: string; bank_connection_id: string },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['bank-connections'] }),
  })
}

export function useSincronizeazaBanca() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (bankConnectionId: string) =>
      (await apiClient.post(`/api/v1/bank/connections/${bankConnectionId}/sync`)).data,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['bank-connections'] })
      queryClient.invalidateQueries({ queryKey: ['bank-accounts'] })
      queryClient.invalidateQueries({ queryKey: ['bank-transactions'] })
    },
  })
}

// Plată automată PIS pentru o factură primită — deschide payment_url (Widget) unde
// userul confirmă o singură dată banca + consimțământul.
export function useInitiazaPlata() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (invoiceId: string) =>
      (await apiClient.post('/api/v1/payments/initiate', { invoice_id: invoiceId })).data as {
        payment_url: string
        payment_id: string
      },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['payments'] }),
  })
}

export function useReimprospateazaStatusPlata() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (paymentId: string) =>
      (await apiClient.post(`/api/v1/payments/${paymentId}/refresh-status`)).data as Payment,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['payments'] })
      queryClient.invalidateQueries({ queryKey: ['live-invoices'] })
    },
  })
}
