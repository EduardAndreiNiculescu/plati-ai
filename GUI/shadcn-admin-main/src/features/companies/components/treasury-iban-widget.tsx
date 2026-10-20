import { useState } from 'react'
import { toast } from 'sonner'
import { Copy, Landmark, Search } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { useTreasuryIban } from '../data/use-companies'

// Generator IBAN Trezorerie: pe baza tipului de taxă, caută contul corect de
// trezorerie — un click pentru copiere, gata de folosit în BT Pay.
export function TreasuryIbanWidget() {
  const [query, setQuery] = useState('TVA')
  const { data: rezultate = [], isFetching } = useTreasuryIban(query)

  function handleCopy(iban: string) {
    navigator.clipboard.writeText(iban)
    toast.success('IBAN copiat', { description: iban })
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className='flex items-center gap-2'>
          <Landmark className='size-4' />
          Generator IBAN Trezorerie
        </CardTitle>
      </CardHeader>
      <CardContent className='space-y-3'>
        <div className='relative'>
          <Search className='absolute left-2.5 top-2.5 size-4 text-muted-foreground' />
          <Input
            placeholder='ex: TVA, impozit venit'
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            className='pl-8'
          />
        </div>

        {isFetching ? (
          <p className='text-sm text-muted-foreground'>Se caută...</p>
        ) : (
          rezultate.map((r) => (
            <div key={r.iban} className='flex items-center justify-between rounded-md border p-3'>
              <div>
                <p className='font-mono text-sm font-medium'>{r.iban}</p>
                <p className='text-xs text-muted-foreground'>{r.denumire_trezorerie}</p>
              </div>
              <Button size='sm' variant='outline' className='gap-1.5' onClick={() => handleCopy(r.iban)}>
                <Copy className='size-3.5' />
                Copy IBAN
              </Button>
            </div>
          ))
        )}
      </CardContent>
    </Card>
  )
}
