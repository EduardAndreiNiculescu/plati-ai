import { createFileRoute } from '@tanstack/react-router'
import { CashLedger } from '@/features/cash-ledger'

export const Route = createFileRoute('/_authenticated/cash-ledger/')({
  component: CashLedger,
})
