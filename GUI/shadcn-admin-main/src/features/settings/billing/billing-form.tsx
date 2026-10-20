import { useState } from 'react'
import { toast } from 'sonner'
import { CreditCard } from 'lucide-react'
import { apiClient } from '@/lib/api-client'
import { useAuthStore } from '@/stores/auth-store'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { Button } from '@/components/ui/button'

export function BillingForm() {
  const [seIncarca, setSeIncarca] = useState(false)
  const email = useAuthStore((state) => state.auth.user?.email)

  async function handleCheckout() {
    if (!email) {
      toast.error('Trebuie să fii autentificat pentru a activa abonamentul.')
      return
    }
    setSeIncarca(true)
    try {
      const { data } = await apiClient.post('/api/v1/billing/checkout', {
        email_client: email,
      })
      window.open(data.checkout_url, '_blank')
    } catch {
      toast.error('Nu am putut porni sesiunea de plată Stripe.')
    } finally {
      setSeIncarca(false)
    }
  }

  return (
    <div className='space-y-6'>
      <Card>
        <CardHeader>
          <CardTitle className='flex items-center gap-2'>
            <CreditCard className='size-4' />
            Abonament Plăți AI
          </CardTitle>
          <CardDescription>
            Plan lunar — automatizare completă a facturilor, task-urilor și registrului de casă.
          </CardDescription>
        </CardHeader>
        <CardContent className='space-y-4'>
          <Button onClick={handleCheckout} disabled={seIncarca}>
            {seIncarca ? 'Se pregătește plata...' : 'Activează abonamentul (Stripe)'}
          </Button>
          <p className='text-sm text-muted-foreground'>
            Vei fi redirecționat către Stripe Checkout pentru plată securizată.
          </p>
        </CardContent>
      </Card>
    </div>
  )
}
