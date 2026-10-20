import { useMemo } from 'react'
import { format, startOfWeek } from 'date-fns'
import { ro } from 'date-fns/locale'
import { Bar, BarChart, ResponsiveContainer, XAxis, YAxis } from 'recharts'
import { invoices } from '@/features/invoices/data/invoices'

export function Overview() {
  const data = useMemo(() => {
    const byWeek = new Map<string, { name: string; total: number; sortKey: string }>()

    for (const invoice of invoices) {
      const emitere = new Date(`${invoice.dataEmitere}T00:00:00`)
      const weekStart = startOfWeek(emitere, { weekStartsOn: 1 })
      const sortKey = format(weekStart, 'yyyy-MM-dd')
      const name = `Săpt. ${format(weekStart, 'd MMM', { locale: ro })}`

      const existing = byWeek.get(sortKey)
      if (existing) {
        existing.total += invoice.sumaTotala
      } else {
        byWeek.set(sortKey, { name, total: invoice.sumaTotala, sortKey })
      }
    }

    return [...byWeek.values()].sort((a, b) => a.sortKey.localeCompare(b.sortKey))
  }, [])

  return (
    <ResponsiveContainer width='100%' height={350}>
      <BarChart data={data}>
        <XAxis
          dataKey='name'
          stroke='#888888'
          fontSize={12}
          tickLine={false}
          axisLine={false}
        />
        <YAxis
          direction='ltr'
          stroke='#888888'
          fontSize={12}
          tickLine={false}
          axisLine={false}
          tickFormatter={(value) => `${value} RON`}
        />
        <Bar
          dataKey='total'
          fill='currentColor'
          radius={[4, 4, 0, 0]}
          className='fill-primary'
        />
      </BarChart>
    </ResponsiveContainer>
  )
}
