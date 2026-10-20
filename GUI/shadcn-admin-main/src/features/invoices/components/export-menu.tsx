import { useState } from 'react'
import { toast } from 'sonner'
import { Download, FileSpreadsheet, Loader2, Mail } from 'lucide-react'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { API_BASE_URL, apiClient } from '@/lib/api-client'

export function ExportMenu() {
  const [emailDialogOpen, setEmailDialogOpen] = useState(false)
  const [email, setEmail] = useState('')
  const [isSending, setIsSending] = useState(false)

  function handleDownloadSaga() {
    // Descărcare directă din browser — endpoint-ul răspunde cu Content-Disposition:
    // attachment, deci navigarea simplă declanșează dialogul nativ „Save As".
    window.open(`${API_BASE_URL}/api/v1/export/saga`, '_blank', 'noopener,noreferrer')
  }

  async function handleSendEmail() {
    if (!email.trim()) return
    setIsSending(true)
    try {
      const { data } = await apiClient.post<{ numar_facturi: number; mock: boolean }>(
        '/api/v1/export/email',
        { email_destinatar: email.trim() }
      )
      toast.success(
        data.mock
          ? `Simulat (Resend mock): ${data.numar_facturi} facturi către ${email.trim()}`
          : `Trimis: ${data.numar_facturi} facturi către ${email.trim()}`
      )
      setEmailDialogOpen(false)
    } catch (error) {
      toast.error('Nu am putut trimite exportul', {
        description: error instanceof Error ? error.message : 'Verifică backend-ul.',
      })
    } finally {
      setIsSending(false)
    }
  }

  return (
    <>
      <DropdownMenu>
        <DropdownMenuTrigger asChild>
          <Button variant='outline' className='gap-2'>
            <Download className='size-4' />
            Export
          </Button>
        </DropdownMenuTrigger>
        <DropdownMenuContent align='end'>
          <DropdownMenuItem onClick={handleDownloadSaga} className='gap-2'>
            <FileSpreadsheet className='size-4' />
            Descarcă XML (SAGA)
          </DropdownMenuItem>
          <DropdownMenuItem onClick={() => setEmailDialogOpen(true)} className='gap-2'>
            <Mail className='size-4' />
            Trimite pe email contabilei
          </DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>

      <Dialog open={emailDialogOpen} onOpenChange={setEmailDialogOpen}>
        <DialogContent className='sm:max-w-sm'>
          <DialogHeader>
            <DialogTitle>Trimite export pe email</DialogTitle>
            <DialogDescription>
              Trimite toate facturile lunii curente ca tabel, direct în inbox — prin Resend.
            </DialogDescription>
          </DialogHeader>
          <div className='space-y-2 py-2'>
            <Label htmlFor='export-email'>Email contabilă</Label>
            <Input
              id='export-email'
              type='email'
              placeholder='contabila@exemplu.ro'
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              disabled={isSending}
            />
          </div>
          <DialogFooter>
            <Button onClick={handleSendEmail} disabled={!email.trim() || isSending} className='gap-2'>
              {isSending && <Loader2 className='size-4 animate-spin' />}
              {isSending ? 'Se trimite...' : 'Trimite'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </>
  )
}
