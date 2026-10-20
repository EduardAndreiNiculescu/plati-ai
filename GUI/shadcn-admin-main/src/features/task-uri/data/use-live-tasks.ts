import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiClient } from '@/lib/api-client'
import { type TaskItem } from './types'

export function useLiveTasks() {
  return useQuery<TaskItem[]>({
    queryKey: ['live-tasks'],
    queryFn: async () => {
      const { data } = await apiClient.get<TaskItem[]>('/api/v1/tasks')
      return data
    },
    refetchInterval: 2000,
    refetchIntervalInBackground: true,
  })
}

export function useToggleTask() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (taskId: string) => {
      const { data } = await apiClient.patch<TaskItem>(`/api/v1/tasks/${taskId}/toggle`)
      return data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['live-tasks'] })
    },
  })
}
