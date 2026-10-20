import { cn } from '@/lib/utils'
import { Badge } from '@/components/ui/badge'
import { invoices, type StatusPlata } from '@/features/invoices/data/invoices'

const ronFormatter = new Intl.NumberFormat('ro-RO', {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
})

const statusStyles: Record<StatusPlata, string> = {
  Platit:
    'border-transparent bg-emerald-500/15 text-emerald-500 dark:text-emerald-400',
  'In asteptare aprobare BT':
    'border-transparent bg-blue-500/15 text-blue-500 dark:text-blue-400',
  'Eroare ANAF':
    'border-transparent bg-red-500/15 text-red-500 dark:text-red-400',
  Neplatit: 'border-transparent bg-muted text-muted-foreground',
}

const statusLabels: Record<StatusPlata, string> = {
  Platit: 'Plătit',
  'In asteptare aprobare BT': 'În așteptare BT',
  'Eroare ANAF': 'Eroare ANAF',
  Neplatit: 'Neplătit',
}

export function RecentSales() {
  const recente = [...invoices]
    .sort((a, b) => b.dataEmitere.localeCompare(a.dataEmitere))
    .slice(0, 5)

  return (
    <div className='space-y-6'>
      {recente.map((invoice) => (
        <div key={invoice.id} className='flex items-center gap-4'>
          <div className='flex flex-1 flex-wrap items-center justify-between gap-2'>
            <div className='space-y-1'>
              <p className='text-sm leading-none font-medium'>
                {invoice.furnizor}
              </p>
              <p className='text-sm text-muted-foreground'>
                {invoice.numarFactura} · {invoice.dataEmitere}
              </p>
            </div>
            <div className='flex flex-col items-end gap-1'>
              <span className='font-medium'>
                {ronFormatter.format(invoice.sumaTotala)} RON
              </span>
              <Badge
                className={cn('text-xs', statusStyles[invoice.statusPlata])}
              >
                {statusLabels[invoice.statusPlata]}
              </Badge>
            </div>
          </div>
        </div>
      ))}
    </div>
  )
}
