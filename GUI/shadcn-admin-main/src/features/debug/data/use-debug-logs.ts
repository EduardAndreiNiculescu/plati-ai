import { useQuery } from '@tanstack/react-query'
import { apiClient } from '@/lib/api-client'
import { type DebugLogEntry } from './types'

// Polling strâns (2s) — vrem să vedem un request venit de pe telefon (WhatsApp sau
// Shortcut iOS) apărând aproape instant în panoul de debug, fără refresh manual.
export function useDebugLogs() {
  return useQuery<DebugLogEntry[]>({
    queryKey: ['debug-logs'],
    queryFn: async () => {
      const { data } = await apiClient.get<DebugLogEntry[]>('/api/v1/debug/logs', {
        params: { limit: 50 },
      })
      return data
    },
    refetchInterval: 2000,
    refetchIntervalInBackground: true,
  })
}
