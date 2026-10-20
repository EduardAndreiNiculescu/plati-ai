import { useQuery } from '@tanstack/react-query'
import { apiClient } from '@/lib/api-client'

export type CheltuialaCategorie = {
  categorie: string
  suma_totala_ron: number
  numar_facturi: number
}

// Cheltuielile pe categorie (ultimele 30 de zile), deduse automat de AI la extragerea
// fiecărei facturi primite — vezi services/fiscal.py:calculeaza_cheltuieli_pe_categorie.
export function useExpensesByCategory() {
  return useQuery<CheltuialaCategorie[]>({
    queryKey: ['expenses-by-category'],
    queryFn: async () => {
      const { data } = await apiClient.get<CheltuialaCategorie[]>('/api/v1/expenses/by-category')
      return data
    },
    refetchInterval: 2000,
    refetchIntervalInBackground: true,
  })
}
