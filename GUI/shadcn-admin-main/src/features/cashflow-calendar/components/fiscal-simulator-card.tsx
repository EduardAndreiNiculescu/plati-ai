import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Calculator } from 'lucide-react'
import { apiClient } from '@/lib/api-client'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'

const ronFormatter = new Intl.NumberFormat('ro-RO', {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
})

type SimulareOptimizareFiscala = {
  profit_brut_actual_ron: number
  impozit_dividende_actual_ron: number
  suma_achizitie_simulata_ron: number
  profit_brut_simulat_ron: number
  impozit_dividende_simulat_ron: number
  economie_ron: number
  mesaj: string
}

// Simulator optimizare fiscală: userul introduce o sumă de achiziție ipotetică
// (stoc, echipamente) și vede în timp real cât scade impozitul pe dividende.
export function FiscalSimulatorCard() {
  const [suma, setSuma] = useState('5000')
  const sumaNumerica = Number(suma) || 0

  const { data: simulare } = useQuery<SimulareOptimizareFiscala>({
    queryKey: ['fiscal-simulate', sumaNumerica],
    queryFn: async () => {
      const { data } = await apiClient.get<SimulareOptimizareFiscala>('/api/v1/fiscal/simulate', {
        params: { suma_achizitie_ron: sumaNumerica },
      })
      return data
    },
    enabled: sumaNumerica >= 0,
  })

  return (
    <Card>
      <CardHeader className='pb-2'>
        <CardTitle className='flex items-center gap-2 text-sm font-medium'>
          <Calculator className='size-4' />
          Simulator Optimizare Fiscală
        </CardTitle>
      </CardHeader>
      <CardContent className='space-y-3'>
        <div className='space-y-1.5'>
          <Label htmlFor='suma-simulare' className='text-xs text-muted-foreground'>
            Sumă achiziție deductibilă ipotetică (RON)
          </Label>
          <Input
            id='suma-simulare'
            type='number'
            min='0'
            step='100'
            value={suma}
            onChange={(event) => setSuma(event.target.value)}
            className='h-8'
          />
        </div>
        {simulare && (
          <div className='rounded-md border border-emerald-500/30 bg-emerald-500/10 p-3'>
            <div className='text-lg font-bold text-emerald-500'>
              Economisești {ronFormatter.format(simulare.economie_ron)} RON
            </div>
            <p className='mt-1 text-xs text-muted-foreground'>{simulare.mesaj}</p>
          </div>
        )}
      </CardContent>
    </Card>
  )
}
