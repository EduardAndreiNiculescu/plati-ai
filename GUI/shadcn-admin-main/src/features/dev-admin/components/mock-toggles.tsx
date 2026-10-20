import { toast } from 'sonner'
import { ToggleLeft } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Label } from '@/components/ui/label'
import { Skeleton } from '@/components/ui/skeleton'
import { Switch } from '@/components/ui/switch'
import { useMockSettings, useToggleMockSetting, type MockSettings } from '../data/use-admin'

const LABEL_TOGGLE: Record<string, string> = {
  oblio_mock: 'Oblio',
  whatsapp_mock: 'WhatsApp (Meta Cloud API)',
  resend_mock: 'Resend (email)',
  anaf_mock: 'ANAF (financiare + trezorerie mock; profil firmă = webservice oficial)',
  stripe_mock: 'Stripe',
}

// Comutator fizic Mock/Real per integrare — schimbă în timp real comportamentul
// backend-ului (in-memory, vezi PATCH /api/v1/admin/mock-settings).
export function MockToggles() {
  const { data: settings, isLoading } = useMockSettings()
  const toggle = useToggleMockSetting()

  if (isLoading || !settings) {
    return (
      <Card>
        <CardHeader>
          <CardTitle className='flex items-center gap-2'>
            <ToggleLeft className='size-4' />
            Mock / Real Toggles
          </CardTitle>
        </CardHeader>
        <CardContent className='space-y-3'>
          <Skeleton className='h-8 w-full' />
          <Skeleton className='h-8 w-full' />
        </CardContent>
      </Card>
    )
  }

  const chei = Object.keys(LABEL_TOGGLE) as (keyof MockSettings)[]

  return (
    <Card>
      <CardHeader>
        <CardTitle className='flex items-center gap-2'>
          <ToggleLeft className='size-4' />
          Mock / Real Toggles
        </CardTitle>
      </CardHeader>
      <CardContent className='space-y-3'>
        {chei.map((cheie) => (
          <div key={cheie} className='flex items-center justify-between'>
            <Label htmlFor={cheie} className='text-sm font-normal'>
              {LABEL_TOGGLE[cheie]}
            </Label>
            <div className='flex items-center gap-2'>
              <span className='text-xs text-muted-foreground'>
                {settings[cheie] ? 'Mock' : 'Real'}
              </span>
              <Switch
                id={cheie}
                checked={!settings[cheie]}
                onCheckedChange={(checked) => {
                  toggle.mutate(
                    { [cheie]: !checked },
                    {
                      onSuccess: () =>
                        toast.success(`${LABEL_TOGGLE[cheie]} -> ${!checked ? 'Mock' : 'Real'}`),
                    }
                  )
                }}
              />
            </div>
          </div>
        ))}
        <p className='pt-2 text-xs text-muted-foreground'>
          AI provider curent: <span className='font-mono'>{settings.ai_provider}</span> (se schimbă
          din .env, nu de aici).
        </p>
      </CardContent>
    </Card>
  )
}
