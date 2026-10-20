import { useQuery } from '@tanstack/react-query'
import { apiClient } from '@/lib/api-client'
import { mapareFacturaBackend, type BackendInvoice } from '../lib/map-backend-invoice'
import { type Invoice } from './invoices'

// Polling strâns (2s) — orice factură nouă intrată prin webhook-ul Twilio sau prin
// scurtătura iOS trebuie să apară pe ecran fără refresh manual.
export function useLiveInvoices() {
  return useQuery<Invoice[]>({
    queryKey: ['live-invoices'],
    queryFn: async () => {
      const { data } = await apiClient.get<BackendInvoice[]>('/api/v1/invoices')
      return data.map(mapareFacturaBackend)
    },
    refetchInterval: 2000,
    refetchIntervalInBackground: true,
  })
}
