import { useQuery } from '@tanstack/react-query'
import { apiClient } from '@/lib/api-client'
import { type CalendarAnalytics } from './types'

export function useCalendarAnalytics() {
  return useQuery({
    queryKey: ['calendar-analytics'],
    queryFn: async () => {
      const { data } = await apiClient.get<CalendarAnalytics>(
        '/api/v1/calendar/analytics'
      )
      return data
    },
    // Polling live — orice factură nouă (Twilio, upload manual) schimbă imediat
    // pragul de TVA și bilanțul de dividende afișate în Fiscal Optimizer.
    refetchInterval: 2000,
    refetchIntervalInBackground: true,
  })
}
