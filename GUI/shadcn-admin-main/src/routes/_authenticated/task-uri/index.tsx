import { createFileRoute } from '@tanstack/react-router'
import { TaskUri } from '@/features/task-uri'

export const Route = createFileRoute('/_authenticated/task-uri/')({
  component: TaskUri,
})
