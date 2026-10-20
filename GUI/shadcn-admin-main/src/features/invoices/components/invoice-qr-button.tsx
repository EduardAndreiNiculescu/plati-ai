import { useState } from 'react'
import { QrCode, Loader2 } from 'lucide-react'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { genereazaQrFactura } from '../lib/epc-qr'
import { type Invoice } from '../data/invoices'

const ronFormatter = new Intl.NumberFormat('ro-RO', {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
})

type InvoiceQrButtonProps = {
  invoice: Invoice
}

export function InvoiceQrButton({ invoice }: InvoiceQrButtonProps) {
  const [open, setOpen] = useState(false)
  const [qr, setQr] = useState<string | null>(invoice.qrCodeBase64 ?? null)
  const [isGenerating, setIsGenerating] = useState(false)

  async function handleOpen(nextOpen: boolean) {
    setOpen(nextOpen)
    if (nextOpen && !qr && invoice.ibanFurnizor) {
      setIsGenerating(true)
      try {
        const dataUri = await genereazaQrFactura(
          invoice.furnizor,
          invoice.ibanFurnizor,
          invoice.sumaTotala,
          invoice.numarFactura,
          'RON'
        )
        setQr(dataUri)
      } finally {
        setIsGenerating(false)
      }
    }
  }

  return (
    <Dialog open={open} onOpenChange={handleOpen}>
      <Button
        size='sm'
        variant='outline'
        className='h-7 gap-1.5 px-2 text-xs'
        onClick={() => handleOpen(true)}
      >
        <QrCode className='size-3.5' />
        QR Plată
      </Button>
      <DialogContent className='sm:max-w-sm'>
        <DialogHeader>
          <DialogTitle>QR de plată — {invoice.numarFactura}</DialogTitle>
          <DialogDescription>
            Scanează din aplicația Banca Transilvania pentru plată instant (SEPA Credit
            Transfer).
          </DialogDescription>
        </DialogHeader>

        <div className='flex flex-col items-center gap-4 py-2'>
          {!invoice.ibanFurnizor ? (
            <p className='py-8 text-center text-sm text-muted-foreground'>
              Factura nu are IBAN de furnizor extras — QR de plată indisponibil.
            </p>
          ) : isGenerating || !qr ? (
            <div className='flex size-52 items-center justify-center rounded-lg border border-dashed'>
              <Loader2 className='size-6 animate-spin text-muted-foreground' />
            </div>
          ) : (
            <img
              src={qr}
              alt={`QR de plată pentru factura ${invoice.numarFactura}`}
              className='size-52 rounded-lg border bg-white p-2'
            />
          )}

          <div className='w-full space-y-1 text-sm'>
            <div className='flex justify-between'>
              <span className='text-muted-foreground'>Furnizor</span>
              <span className='font-medium'>{invoice.furnizor}</span>
            </div>
            <div className='flex justify-between'>
              <span className='text-muted-foreground'>IBAN</span>
              <span className='font-mono text-xs'>{invoice.ibanFurnizor ?? '—'}</span>
            </div>
            <div className='flex justify-between'>
              <span className='text-muted-foreground'>Sumă</span>
              <span className='font-semibold'>
                {ronFormatter.format(invoice.sumaTotala)} RON
              </span>
            </div>
          </div>
        </div>
      </DialogContent>
    </Dialog>
  )
}
