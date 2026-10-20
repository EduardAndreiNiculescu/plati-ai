import { createFileRoute } from '@tanstack/react-router'
import { CashflowCalendar } from '@/features/cashflow-calendar'

export const Route = createFileRoute('/_authenticated/cashflow-calendar/')({
  component: CashflowCalendar,
})
