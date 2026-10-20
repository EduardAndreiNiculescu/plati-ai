import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiClient } from '@/lib/api-client'

export type TipMiscareCasa = 'incasare' | 'plata'

export type MiscareCasa = {
  id: string
  tenant_id: string
  tip: TipMiscareCasa
  suma_ron: number
  descriere: string | null
  sursa: string | null
  creat_la: string
}

export type NouaMiscareCasa = {
  suma_ron: number
  tip: TipMiscareCasa
  descriere?: string
}

// Soldul curent al Registrului de Casă — calculat live pe backend (nu stocat separat),
// vezi services/cash_ledger.py:calculeaza_sold_casa.
export function useCashLedgerBalance() {
  return useQuery<{ sold_casa_ron: number }>({
    queryKey: ['cash-ledger-balance'],
    queryFn: async () => {
      const { data } = await apiClient.get('/api/v1/cash-ledger/balance')
      return data
    },
    refetchInterval: 3000,
    refetchIntervalInBackground: true,
  })
}

export function useCashLedgerList() {
  return useQuery<MiscareCasa[]>({
    queryKey: ['cash-ledger-list'],
    queryFn: async () => {
      const { data } = await apiClient.get('/api/v1/cash-ledger')
      return data
    },
    refetchInterval: 3000,
    refetchIntervalInBackground: true,
  })
}

export function useAdaugaMiscareCasa() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (payload: NouaMiscareCasa) => {
      const { data } = await apiClient.post('/api/v1/cash-ledger', payload)
      return data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['cash-ledger-balance'] })
      queryClient.invalidateQueries({ queryKey: ['cash-ledger-list'] })
    },
  })
}
