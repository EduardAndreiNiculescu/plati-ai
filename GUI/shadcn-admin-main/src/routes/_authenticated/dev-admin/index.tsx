import { createFileRoute } from '@tanstack/react-router'
import { DevAdmin } from '@/features/dev-admin'

export const Route = createFileRoute('/_authenticated/dev-admin/')({
  component: DevAdmin,
})
