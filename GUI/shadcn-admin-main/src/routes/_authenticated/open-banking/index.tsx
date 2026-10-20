import { createFileRoute } from '@tanstack/react-router'
import { OpenBanking } from '@/features/open-banking'

export const Route = createFileRoute('/_authenticated/open-banking/')({
  component: OpenBanking,
})
