import { useState } from 'react'
import { toast } from 'sonner'
import { Eye, Loader2, Search } from 'lucide-react'
import {
  Bar,
  BarChart,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { Badge } from '@/components/ui/badge'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { useSearchCompanies, useStalkCompany } from '../data/use-companies'
import { type StalkResponse } from '../data/types'

const ronFormatter = new Intl.NumberFormat('ro-RO', {
  minimumFractionDigits: 0,
  maximumFractionDigits: 0,
})

// „Stalker Fiscal": caută un competitor după nume/CUI, trage istoricul financiar pe
// 8 ani și îl afișează într-un grafic cinematic — cifră de afaceri, profit, datorii.
export function StalkerFiscal() {
  const [query, setQuery] = useState('')
  const [rezultat, setRezultat] = useState<StalkResponse | null>(null)
  const { data: sugestii = [] } = useSearchCompanies(query)
  const stalk = useStalkCompany()

  function handleStalk(cui: string) {
    stalk.mutate(cui, {
      onSuccess: (data) => {
        setRezultat(data)
        setQuery('')
        toast.success('Date financiare preluate', { description: data.companie.denumire })
      },
      onError: (error) => {
        toast.error('Nu am putut prelua datele competitorului', {
          description: error instanceof Error ? error.message : 'Verifică CUI-ul/numele.',
        })
      },
    })
  }

  const dateGrafic = rezultat?.financiare.map((f) => ({
    an: String(f.an),
    'Cifră de afaceri': f.cifra_afaceri_ron,
    'Profit net': f.profit_net_ron,
    Datorii: f.datorii_ron,
  }))

  return (
    <Card>
      <CardHeader>
        <CardTitle className='flex items-center gap-2'>
          <Eye className='size-4' />
          Stalker Fiscal — comparație competitori
        </CardTitle>
      </CardHeader>
      <CardContent className='space-y-4'>
        <div className='relative'>
          <Search className='absolute left-2.5 top-2.5 size-4 text-muted-foreground' />
          <Input
            placeholder='Caută competitor după nume sau CUI...'
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            className='pl-8'
          />
          {sugestii.length > 0 && (
            <div className='absolute z-10 mt-1 w-full rounded-md border bg-popover p-1 shadow-md'>
              {sugestii.map((s) => (
                <button
                  key={s.cui}
                  onClick={() => handleStalk(s.cui)}
                  disabled={stalk.isPending}
                  className='flex w-full items-center justify-between rounded-sm px-2 py-1.5 text-left text-sm hover:bg-accent'
                >
                  <span>{s.denumire}</span>
                  <span className='text-xs text-muted-foreground'>{s.cui}</span>
                </button>
              ))}
            </div>
          )}
        </div>

        {stalk.isPending && (
          <div className='flex items-center justify-center gap-2 py-8 text-sm text-muted-foreground'>
            <Loader2 className='size-4 animate-spin' />
            Se preiau datele financiare...
          </div>
        )}

        {rezultat && !stalk.isPending && (
          <div className='space-y-3'>
            <div className='flex flex-wrap items-center gap-2'>
              <span className='font-medium'>{rezultat.companie.denumire}</span>
              <Badge variant='outline'>{rezultat.companie.cui}</Badge>
              {rezultat.companie.cod_caen && (
                <Badge variant='outline' className='text-muted-foreground'>
                  CAEN {rezultat.companie.cod_caen}
                </Badge>
              )}
            </div>
            <ResponsiveContainer width='100%' height={280}>
              <BarChart data={dateGrafic}>
                <XAxis dataKey='an' stroke='#888888' fontSize={12} tickLine={false} axisLine={false} />
                <YAxis
                  stroke='#888888'
                  fontSize={12}
                  tickLine={false}
                  axisLine={false}
                  tickFormatter={(value) => ronFormatter.format(value)}
                />
                <Tooltip formatter={(value) => `${ronFormatter.format(Number(value))} RON`} />
                <Legend />
                <Bar dataKey='Cifră de afaceri' fill='#0ea5e9' radius={[4, 4, 0, 0]} />
                <Bar dataKey='Profit net' fill='#10b981' radius={[4, 4, 0, 0]} />
                <Bar dataKey='Datorii' fill='#ef4444' radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </CardContent>
    </Card>
  )
}
