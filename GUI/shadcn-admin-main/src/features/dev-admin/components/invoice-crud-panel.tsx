import { useState } from 'react'
import { toast } from 'sonner'
import { Database, Loader2, Plus, Save, Trash2 } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import {
  Dialog,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { useLiveInvoices } from '@/features/invoices/data/use-live-invoices'
import {
  useAdminCreateInvoice,
  useAdminDeleteInvoice,
  useAdminUpdateInvoice,
} from '../data/use-admin'

const STATUS_BACKEND: Record<string, string> = {
  Neplatit: 'neplatit',
  Platit: 'platit',
  'In asteptare aprobare BT': 'in_asteptare_aprobare_bt',
}

export function InvoiceCrudPanel() {
  const { data: invoices = [], isLoading } = useLiveInvoices()
  const updateInvoice = useAdminUpdateInvoice()
  const deleteInvoice = useAdminDeleteInvoice()
  const createInvoice = useAdminCreateInvoice()

  const [editId, setEditId] = useState<string | null>(null)
  const [editSuma, setEditSuma] = useState('')
  const [editStatus, setEditStatus] = useState('Neplatit')

  const [createOpen, setCreateOpen] = useState(false)
  const [nume, setNume] = useState('')
  const [numarFactura, setNumarFactura] = useState('')
  const [suma, setSuma] = useState('')
  const [dataEmitere, setDataEmitere] = useState(new Date().toISOString().slice(0, 10))

  function startEdit(id: string, sumaActuala: number, statusActual: string) {
    setEditId(id)
    setEditSuma(String(sumaActuala))
    setEditStatus(statusActual)
  }

  function saveEdit(id: string) {
    updateInvoice.mutate(
      { id, payload: { suma_totala: Number(editSuma), status_plata: STATUS_BACKEND[editStatus] } },
      {
        onSuccess: () => {
          toast.success('Factură actualizată')
          setEditId(null)
        },
      }
    )
  }

  function handleCreate() {
    createInvoice.mutate(
      {
        nume_furnizor: nume,
        numar_factura: numarFactura,
        suma_totala: Number(suma),
        data_emitere: dataEmitere,
      },
      {
        onSuccess: () => {
          toast.success('Tranzacție creată')
          setCreateOpen(false)
          setNume('')
          setNumarFactura('')
          setSuma('')
        },
      }
    )
  }

  return (
    <Card>
      <CardHeader className='flex flex-row items-center justify-between space-y-0'>
        <CardTitle className='flex items-center gap-2'>
          <Database className='size-4' />
          CRUD Facturi (Postgres)
        </CardTitle>
        <Dialog open={createOpen} onOpenChange={setCreateOpen}>
          <DialogTrigger asChild>
            <Button size='sm' className='gap-1.5'>
              <Plus className='size-3.5' />
              Tranzacție nouă
            </Button>
          </DialogTrigger>
          <DialogContent className='sm:max-w-sm'>
            <DialogHeader>
              <DialogTitle>Adaugă tranzacție direct în DB</DialogTitle>
            </DialogHeader>
            <div className='space-y-3 py-2'>
              <div className='space-y-1.5'>
                <Label>Furnizor</Label>
                <Input value={nume} onChange={(e) => setNume(e.target.value)} />
              </div>
              <div className='space-y-1.5'>
                <Label>Nr. factură</Label>
                <Input value={numarFactura} onChange={(e) => setNumarFactura(e.target.value)} />
              </div>
              <div className='space-y-1.5'>
                <Label>Sumă (RON)</Label>
                <Input type='number' value={suma} onChange={(e) => setSuma(e.target.value)} />
              </div>
              <div className='space-y-1.5'>
                <Label>Data emitere</Label>
                <Input type='date' value={dataEmitere} onChange={(e) => setDataEmitere(e.target.value)} />
              </div>
            </div>
            <DialogFooter>
              <Button onClick={handleCreate} disabled={!nume || !numarFactura || !suma}>
                Creează
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>
      </CardHeader>
      <CardContent>
        {isLoading ? (
          <p className='text-sm text-muted-foreground'>Se încarcă...</p>
        ) : (
          <div className='space-y-2'>
            {invoices.slice(0, 15).map((invoice) => (
              <div key={invoice.id} className='flex items-center gap-3 rounded-md border p-2.5 text-sm'>
                <div className='flex-1'>
                  <p className='font-medium'>{invoice.furnizor}</p>
                  <p className='text-xs text-muted-foreground'>{invoice.numarFactura}</p>
                </div>

                {editId === invoice.id ? (
                  <>
                    <Input
                      type='number'
                      value={editSuma}
                      onChange={(e) => setEditSuma(e.target.value)}
                      className='h-8 w-28'
                    />
                    <Select value={editStatus} onValueChange={setEditStatus}>
                      <SelectTrigger className='h-8 w-40'>
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value='Neplatit'>Neplătit</SelectItem>
                        <SelectItem value='Platit'>Plătit</SelectItem>
                        <SelectItem value='In asteptare aprobare BT'>În așteptare BT</SelectItem>
                      </SelectContent>
                    </Select>
                    <Button
                      size='icon'
                      variant='ghost'
                      className='size-8'
                      onClick={() => saveEdit(invoice.id)}
                      disabled={updateInvoice.isPending}
                    >
                      {updateInvoice.isPending ? (
                        <Loader2 className='size-4 animate-spin' />
                      ) : (
                        <Save className='size-4' />
                      )}
                    </Button>
                  </>
                ) : (
                  <>
                    <Badge variant='outline'>{invoice.sumaTotala.toFixed(2)} RON</Badge>
                    <Badge variant='outline'>{invoice.statusPlata}</Badge>
                    <Button
                      size='sm'
                      variant='outline'
                      onClick={() => startEdit(invoice.id, invoice.sumaTotala, invoice.statusPlata)}
                    >
                      Editează
                    </Button>
                    <Button
                      size='icon'
                      variant='ghost'
                      className='size-8 text-red-500'
                      onClick={() => deleteInvoice.mutate(invoice.id)}
                    >
                      <Trash2 className='size-4' />
                    </Button>
                  </>
                )}
              </div>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  )
}
