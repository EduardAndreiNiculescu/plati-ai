import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiClient } from '@/lib/api-client'

export type MockSettings = {
  oblio_mock: boolean
  whatsapp_mock: boolean
  resend_mock: boolean
  anaf_mock: boolean
  stripe_mock: boolean
  ai_provider: string
}

export type LogEntry = {
  timestamp: string
  nivel: string
  logger: string
  mesaj: string
}

export function useMockSettings() {
  return useQuery<MockSettings>({
    queryKey: ['admin-mock-settings'],
    queryFn: async () => {
      const { data } = await apiClient.get<MockSettings>('/api/v1/admin/mock-settings')
      return data
    },
  })
}

export function useToggleMockSetting() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (partial: Partial<MockSettings>) => {
      const { data } = await apiClient.patch<MockSettings>('/api/v1/admin/mock-settings', partial)
      return data
    },
    onSuccess: (data) => queryClient.setQueryData(['admin-mock-settings'], data),
  })
}

export function useAdminLogs() {
  return useQuery<LogEntry[]>({
    queryKey: ['admin-logs'],
    queryFn: async () => {
      const { data } = await apiClient.get<LogEntry[]>('/api/v1/admin/logs', { params: { limit: 50 } })
      return data
    },
    refetchInterval: 3000,
    refetchIntervalInBackground: true,
  })
}

export function useSagaPreview() {
  return useQuery<{ xml: string; numar_facturi: number }>({
    queryKey: ['admin-saga-preview'],
    queryFn: async () => {
      const { data } = await apiClient.get('/api/v1/admin/saga-preview')
      return data
    },
  })
}

export function useAdminUpdateInvoice() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async ({ id, payload }: { id: string; payload: Record<string, unknown> }) => {
      const { data } = await apiClient.patch(`/api/v1/admin/invoices/${id}`, payload)
      return data
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['live-invoices'] }),
  })
}

export function useAdminDeleteInvoice() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (id: string) => {
      await apiClient.delete(`/api/v1/admin/invoices/${id}`)
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['live-invoices'] }),
  })
}

export function useAdminCreateInvoice() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (payload: Record<string, unknown>) => {
      const { data } = await apiClient.post('/api/v1/admin/invoices', payload)
      return data
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['live-invoices'] }),
  })
}
