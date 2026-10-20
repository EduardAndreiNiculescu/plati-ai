import { toast } from 'sonner'
import { Landmark, Loader2 } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { useInitiazaPlata } from '@/features/open-banking/data/use-open-banking'
import { type Invoice } from '../data/invoices'

type Props = {
  invoice: Invoice
}

// Plată automată (PIS, Salt Edge) pentru o factură primită neplătită — deschide
// Widget-ul de plată într-un tab nou; userul confirmă o singură dată banca + suma.
export function InvoicePayButton({ invoice }: Props) {
  const initiaza = useInitiazaPlata()

  function handleClick() {
    initiaza.mutate(invoice.id, {
      onSuccess: (data) => {
        window.open(data.payment_url, '_blank', 'noopener,noreferrer')
        toast.info('Confirmă plata în tab-ul nou deschis.')
      },
      onError: (error) => {
        const detail =
          (error as { response?: { data?: { detail?: string } } })?.response?.data?.detail
        toast.error(detail || 'Nu am putut iniția plata.')
      },
    })
  }

  return (
    <Button
      size='sm'
      variant='outline'
      className='h-7 gap-1.5 px-2 text-xs'
      onClick={handleClick}
      disabled={initiaza.isPending}
    >
      {initiaza.isPending ? <Loader2 className='size-3.5 animate-spin' /> : <Landmark className='size-3.5' />}
      Plătește automat
    </Button>
  )
}
