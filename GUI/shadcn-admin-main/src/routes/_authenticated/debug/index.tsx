import { createFileRoute } from '@tanstack/react-router'
import { Debug } from '@/features/debug'

export const Route = createFileRoute('/_authenticated/debug/')({
  component: Debug,
})
