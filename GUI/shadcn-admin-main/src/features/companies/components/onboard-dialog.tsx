import { useState } from 'react'
import { toast } from 'sonner'
import { Building2, Loader2 } from 'lucide-react'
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
import { useOnboardCompany } from '../data/use-companies'

// Onboarding cu fricțiune zero: userul introduce doar CUI-ul, restul (denumire,
// adresă, CAEN, stare ONRC) vine automat de la ANAF.
export function OnboardDialog() {
  const [open, setOpen] = useState(false)
  const [cui, setCui] = useState('')
  const onboard = useOnboardCompany()

  function handleSubmit() {
    if (!cui.trim()) return
    onboard.mutate(cui.trim(), {
      onSuccess: (companie) => {
        toast.success('Firmă onboardată', { description: companie.denumire })
        setOpen(false)
        setCui('')
      },
      onError: (error) => {
        toast.error('Nu am putut prelua datele firmei', {
          description: error instanceof Error ? error.message : 'Verifică CUI-ul.',
        })
      },
    })
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button className='gap-2'>
          <Building2 className='size-4' />
          Onboarding CUI
        </Button>
      </DialogTrigger>
      <DialogContent className='sm:max-w-sm'>
        <DialogHeader>
          <DialogTitle>Onboarding cu fricțiune zero</DialogTitle>
          <DialogDescription>
            Introdu doar CUI-ul firmei tale — restul (denumire, adresă, CAEN, stare ONRC) vine automat.
          </DialogDescription>
        </DialogHeader>
        <div className='space-y-2 py-2'>
          <Label htmlFor='onboard-cui'>CUI</Label>
          <Input
            id='onboard-cui'
            placeholder='ex: 14399840'
            value={cui}
            onChange={(event) => setCui(event.target.value)}
            disabled={onboard.isPending}
          />
        </div>
        <DialogFooter>
          <Button onClick={handleSubmit} disabled={!cui.trim() || onboard.isPending} className='gap-2'>
            {onboard.isPending && <Loader2 className='size-4 animate-spin' />}
            {onboard.isPending ? 'Se preiau datele...' : 'Onboardează'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
