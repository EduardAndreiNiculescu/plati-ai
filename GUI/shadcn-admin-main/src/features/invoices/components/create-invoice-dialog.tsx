import { useState } from 'react'
import { toast } from 'sonner'
import { FilePlus2, Loader2 } from 'lucide-react'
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
import { Textarea } from '@/components/ui/textarea'
import { apiClient } from '@/lib/api-client'
import { mapareFacturaBackend, type BackendInvoice } from '../lib/map-backend-invoice'
import { type Invoice } from '../data/invoices'

type CreateInvoiceDialogProps = {
  onInvoiceCreated: (invoice: Invoice) => void
}

const azi = new Date().toISOString().slice(0, 10)

export function CreateInvoiceDialog({ onInvoiceCreated }: CreateInvoiceDialogProps) {
  const [open, setOpen] = useState(false)
  const [clientName, setClientName] = useState('')
  const [clientPhone, setClientPhone] = useState('')
  const [amount, setAmount] = useState('')
  const [description, setDescription] = useState('')
  const [dueDate, setDueDate] = useState('')
  const [isSaving, setIsSaving] = useState(false)

  const isValid = Boolean(clientName.trim() && Number(amount) > 0 && description.trim() && dueDate)

  function resetForm() {
    setClientName('')
    setClientPhone('')
    setAmount('')
    setDescription('')
    setDueDate('')
  }

  async function handleSubmit() {
    if (!isValid) return
    setIsSaving(true)
    try {
      const { data } = await apiClient.post<BackendInvoice>('/api/v1/create-invoice', {
        client_name: clientName.trim(),
        client_phone: clientPhone.trim() || null,
        amount: Number(amount),
        description: description.trim(),
        due_date: dueDate,
      })
      const invoice = mapareFacturaBackend(data)
      onInvoiceCreated(invoice)
      toast.success('Factură emisă cu succes', {
        description: `${clientName.trim()} — ${Number(amount).toFixed(2)} RON`,
      })
      setOpen(false)
      resetForm()
    } catch (error) {
      toast.error('Nu am putut emite factura', {
        description:
          error instanceof Error
            ? error.message
            : 'Verifică dacă backend-ul FastAPI rulează pe portul 8000 (run.bat).',
      })
    } finally {
      setIsSaving(false)
    }
  }

  return (
    <Dialog
      open={open}
      onOpenChange={(nextOpen) => {
        setOpen(nextOpen)
        if (!nextOpen) resetForm()
      }}
    >
      <DialogTrigger asChild>
        <Button variant='outline' className='gap-2'>
          <FilePlus2 className='size-4' />
          Emitere Factură Nouă
        </Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Emite o factură nouă</DialogTitle>
          <DialogDescription>
            Intră direct în baza de date, cu QR de plată generat automat — la fel ca
            facturile primite. Poți face asta și din AI Copilot, scriind direct „emite o
            factură pentru...”.
          </DialogDescription>
        </DialogHeader>

        <div className='space-y-4 py-2'>
          <div className='space-y-2'>
            <Label htmlFor='client-name'>Client</Label>
            <Input
              id='client-name'
              placeholder='ex: Bravo RGB SA'
              value={clientName}
              onChange={(event) => setClientName(event.target.value)}
              disabled={isSaving}
            />
          </div>
          <div className='space-y-2'>
            <Label htmlFor='client-phone'>Telefon client (WhatsApp, opțional)</Label>
            <Input
              id='client-phone'
              placeholder='ex: 40712345678'
              value={clientPhone}
              onChange={(event) => setClientPhone(event.target.value)}
              disabled={isSaving}
            />
            <p className='text-xs text-muted-foreground'>
              Dacă îl completezi, poți trimite reminder-e de plată 1-Tap direct din tabelul de facturi.
            </p>
          </div>
          <div className='space-y-2'>
            <Label htmlFor='amount'>Sumă (RON)</Label>
            <Input
              id='amount'
              type='number'
              min='0'
              step='0.01'
              placeholder='1500.00'
              value={amount}
              onChange={(event) => setAmount(event.target.value)}
              disabled={isSaving}
            />
          </div>
          <div className='space-y-2'>
            <Label htmlFor='description'>Descriere</Label>
            <Textarea
              id='description'
              placeholder='ex: Servicii consultanță IT — Iulie 2026'
              value={description}
              onChange={(event) => setDescription(event.target.value)}
              disabled={isSaving}
            />
          </div>
          <div className='space-y-2'>
            <Label htmlFor='due-date'>Scadență</Label>
            <Input
              id='due-date'
              type='date'
              min={azi}
              value={dueDate}
              onChange={(event) => setDueDate(event.target.value)}
              disabled={isSaving}
            />
          </div>
        </div>

        <DialogFooter>
          <Button onClick={handleSubmit} disabled={!isValid || isSaving} className='gap-2'>
            {isSaving && <Loader2 className='size-4 animate-spin' />}
            {isSaving ? 'Se emite...' : 'Emite factura'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
