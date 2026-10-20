import { useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { Loader2 } from 'lucide-react'
import { apiClient } from '@/lib/api-client'
import { cn } from '@/lib/utils'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { type Invoice } from '../data/invoices'

type Props = {
  invoice: Invoice
}

// Afișează deductibilitatea unei cheltuieli (50% / 100%) și, dacă e „în așteptare”
// (deductibilityPct null — tipic combustibil), oferă butoane 50%/100% ca s-o confirmi
// direct din tabel (echivalentul răspunsului pe WhatsApp). Doar pentru facturi Primite.
export function InvoiceDeductibilityCell({ invoice }: Props) {
  const queryClient = useQueryClient()
  const [seSalveaza, setSeSalveaza] = useState<number | null>(null)

  if (invoice.tipFactura === 'Emisa') return null

  async function seteaza(pct: number) {
    setSeSalveaza(pct)
    try {
      await apiClient.patch(`/api/v1/invoices/${invoice.id}/deductibility`, { pct })
      await queryClient.invalidateQueries({ queryKey: ['live-invoices'] })
      toast.success(`Factura ${invoice.numarFactura} marcată ca ${pct}% deductibilă.`)
    } catch {
      toast.error('Nu am putut salva deductibilitatea.')
    } finally {
      setSeSalveaza(null)
    }
  }

  if (invoice.deductibilityPct === 50 || invoice.deductibilityPct === 100) {
    const deductibil100 = invoice.deductibilityPct === 100
    return (
      <Badge
        variant='outline'
        className={cn(
          deductibil100
            ? 'border-emerald-500/30 text-emerald-500 dark:text-emerald-400'
            : 'border-amber-500/30 text-amber-500 dark:text-amber-400'
        )}
      >
        {invoice.deductibilityPct}% deductibil
      </Badge>
    )
  }

  // Butoanele de confirmare 50/100 apar doar pentru combustibil (singura cheltuială cu
  // deductibilitate ambiguă, în așteptare). Restul cheltuielilor primite fără procent
  // setat nu aglomerează coloana.
  if (invoice.categorieCheltuiala !== 'combustibil') {
    return <span className='text-xs text-muted-foreground'>—</span>
  }

  return (
    <div className='flex items-center gap-1' title='Combustibil — confirmă deductibilitatea (50% uz mixt / 100% uz exclusiv firmă)'>
      {[50, 100].map((pct) => (
        <Button
          key={pct}
          size='sm'
          variant='outline'
          className='h-6 px-1.5 text-xs'
          disabled={seSalveaza !== null}
          onClick={() => seteaza(pct)}
        >
          {seSalveaza === pct ? <Loader2 className='size-3 animate-spin' /> : `${pct}%`}
        </Button>
      ))}
    </div>
  )
}
