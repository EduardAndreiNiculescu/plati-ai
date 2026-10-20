import { useState } from 'react'
import { toast } from 'sonner'
import { Loader2, MessageCircleWarning } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { apiClient } from '@/lib/api-client'
import { type Invoice } from '../data/invoices'

type InvoiceReminderButtonProps = {
  invoice: Invoice
}

// Recuperare creanțe 1-Tap: cere backend-ului link-ul wa.me precompletat (mesaj +
// sumă + IBAN) și îl deschide direct în tab nou — userul doar apasă Send în WhatsApp.
export function InvoiceReminderButton({ invoice }: InvoiceReminderButtonProps) {
  const [isLoading, setIsLoading] = useState(false)

  async function handleClick() {
    setIsLoading(true)
    try {
      const { data } = await apiClient.get<{ link: string }>(
        `/api/v1/invoices/${invoice.id}/reminder-link`
      )
      window.open(data.link, '_blank', 'noopener,noreferrer')
    } catch (error) {
      toast.error('Nu am putut genera reminder-ul', {
        description:
          error instanceof Error
            ? error.message
            : 'Factura nu are un număr de telefon salvat pentru client.',
      })
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <Button
      size='sm'
      variant='outline'
      className='h-7 gap-1.5 px-2 text-xs'
      onClick={handleClick}
      disabled={isLoading}
    >
      {isLoading ? (
        <Loader2 className='size-3.5 animate-spin' />
      ) : (
        <MessageCircleWarning className='size-3.5' />
      )}
      Reminder WhatsApp
    </Button>
  )
}
