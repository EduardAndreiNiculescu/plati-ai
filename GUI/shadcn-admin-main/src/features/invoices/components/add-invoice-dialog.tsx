import { useState } from 'react'
import { toast } from 'sonner'
import { Loader2, Upload } from 'lucide-react'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { apiClient } from '@/lib/api-client'
import { mapareFacturaBackend, type BackendInvoice } from '../lib/map-backend-invoice'
import { type Invoice } from '../data/invoices'

type AddInvoiceDialogProps = {
  onInvoiceAdded: (invoice: Invoice) => void
}

export function AddInvoiceDialog({ onInvoiceAdded }: AddInvoiceDialogProps) {
  const [open, setOpen] = useState(false)
  const [file, setFile] = useState<File | null>(null)
  const [isUploading, setIsUploading] = useState(false)

  async function handleUpload() {
    if (!file) return
    setIsUploading(true)
    try {
      const formData = new FormData()
      formData.append('file', file)
      const { data } = await apiClient.post<BackendInvoice>(
        '/api/v1/extract-invoice',
        formData
      )
      const invoice = mapareFacturaBackend(data)
      onInvoiceAdded(invoice)
      toast.success('Factură adăugată din backend-ul real', {
        description: `${invoice.furnizor} — ${invoice.sumaTotala.toFixed(2)} RON`,
      })
      setOpen(false)
      setFile(null)
    } catch (error) {
      toast.error('Nu am putut procesa factura', {
        description:
          error instanceof Error
            ? error.message
            : 'Verifică dacă backend-ul FastAPI rulează pe portul 8000 (run.bat).',
      })
    } finally {
      setIsUploading(false)
    }
  }

  return (
    <Dialog
      open={open}
      onOpenChange={(nextOpen) => {
        setOpen(nextOpen)
        if (!nextOpen) setFile(null)
      }}
    >
      <DialogTrigger asChild>
        <Button className='gap-2'>
          <Upload className='size-4' />
          Adaugă Factură
        </Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Adaugă factură (upload real)</DialogTitle>
          <DialogDescription>
            Încarci un PDF sau o poză a facturii — Gemini extrage datele și generează
            automat QR-ul de plată, direct din backend-ul real (nu date demo).
          </DialogDescription>
        </DialogHeader>

        <div className='space-y-2 py-2'>
          <Label htmlFor='invoice-file'>Fișier factură</Label>
          <Input
            id='invoice-file'
            type='file'
            accept='.pdf,.png,.jpg,.jpeg,.webp'
            onChange={(event) => setFile(event.target.files?.[0] ?? null)}
            disabled={isUploading}
          />
        </div>

        <DialogFooter>
          <Button onClick={handleUpload} disabled={!file || isUploading} className='gap-2'>
            {isUploading && <Loader2 className='size-4 animate-spin' />}
            {isUploading ? 'Se procesează cu Gemini...' : 'Încarcă și extrage'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
