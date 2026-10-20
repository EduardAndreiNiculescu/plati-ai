import { useState } from 'react'
import { toast } from 'sonner'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Switch } from '@/components/ui/switch'
import { Badge } from '@/components/ui/badge'

export function IntegrationsForm() {
  const [oblioEmail, setOblioEmail] = useState('test@firma.ro')
  const [oblioSecret, setOblioSecret] = useState('••••••••••••••••')

  const [btClientId, setBtClientId] = useState('')
  const [btSandbox, setBtSandbox] = useState(true)

  function handleSaveOblio(event: React.FormEvent) {
    event.preventDefault()
    toast.success('Credențiale Oblio salvate (mock).', {
      description: `Email: ${oblioEmail}`,
    })
  }

  function handleSaveBt(event: React.FormEvent) {
    event.preventDefault()
    toast.success('Conexiune Banca Transilvania salvată (mock).', {
      description: btSandbox
        ? 'Mod activ: Sandbox'
        : 'Mod activ: Production',
    })
  }

  return (
    <div className='space-y-6'>
      <Card>
        <CardHeader>
          <CardTitle>Oblio</CardTitle>
          <CardDescription>
            Facturile procesate din WhatsApp sunt trimise automat în contul
            tău Oblio pentru înregistrarea cheltuielilor.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSaveOblio} className='space-y-4'>
            <div className='space-y-2'>
              <Label htmlFor='oblio-email'>Oblio Email</Label>
              <Input
                id='oblio-email'
                type='email'
                placeholder='contact@firma.ro'
                value={oblioEmail}
                onChange={(e) => setOblioEmail(e.target.value)}
              />
            </div>
            <div className='space-y-2'>
              <Label htmlFor='oblio-secret'>Oblio API Secret</Label>
              <Input
                id='oblio-secret'
                type='password'
                placeholder='API Secret Key'
                value={oblioSecret}
                onChange={(e) => setOblioSecret(e.target.value)}
              />
              <p className='text-xs text-muted-foreground'>
                Cheia este criptată AES-256-GCM înainte de a fi salvată.
              </p>
            </div>
            <Button type='submit'>Salvează credențialele Oblio</Button>
          </form>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Banca Transilvania</CardTitle>
          <CardDescription>
            Conexiunea folosită pentru a pregăti schițele de plată în contul
            tău BT.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSaveBt} className='space-y-4'>
            <div className='space-y-2'>
              <Label htmlFor='bt-client-id'>BT Client ID</Label>
              <Input
                id='bt-client-id'
                placeholder='ex: BT-PROD-88213'
                value={btClientId}
                onChange={(e) => setBtClientId(e.target.value)}
              />
            </div>

            <div className='flex items-center justify-between rounded-lg border p-4'>
              <div className='space-y-0.5'>
                <div className='flex items-center gap-2'>
                  <Label htmlFor='bt-sandbox-mode'>
                    {btSandbox ? 'Sandbox Mode' : 'Production Mode'}
                  </Label>
                  <Badge variant={btSandbox ? 'secondary' : 'default'}>
                    {btSandbox ? 'Test' : 'Live'}
                  </Badge>
                </div>
                <p className='text-sm text-muted-foreground'>
                  {btSandbox
                    ? 'Plățile sunt simulate, fără mișcări reale de bani.'
                    : 'Atenție: plățile trimise vor mișca bani reali din contul BT.'}
                </p>
              </div>
              <Switch
                id='bt-sandbox-mode'
                checked={!btSandbox}
                onCheckedChange={(checked) => setBtSandbox(!checked)}
              />
            </div>

            <Button type='submit'>Salvează conexiunea BT</Button>
          </form>
        </CardContent>
      </Card>
    </div>
  )
}
