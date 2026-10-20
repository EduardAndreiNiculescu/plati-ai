import { useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { AlertTriangle, Check, Pencil, PiggyBank, Radar, ShieldCheck, TrendingUp, X } from 'lucide-react'
import { cn } from '@/lib/utils'
import { apiClient } from '@/lib/api-client'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Progress } from '@/components/ui/progress'
import { Skeleton } from '@/components/ui/skeleton'
import { type CalendarAnalytics, type StatusPragTva } from '../data/types'
import { FiscalSimulatorCard } from './fiscal-simulator-card'

const ronFormatter = new Intl.NumberFormat('ro-RO', {
  minimumFractionDigits: 0,
  maximumFractionDigits: 0,
})

const STIL_STATUS_TVA: Record<StatusPragTva, { text: string; bar: string; badge: string }> = {
  ok: {
    text: 'text-emerald-500',
    bar: 'bg-emerald-500',
    badge: 'bg-emerald-500/15 text-emerald-500 border-emerald-500/30',
  },
  avertizare: {
    text: 'text-orange-500',
    bar: 'bg-orange-500',
    badge: 'bg-orange-500/15 text-orange-500 border-orange-500/30',
  },
  depasit: {
    text: 'text-red-500',
    bar: 'bg-red-500',
    badge: 'bg-red-500/15 text-red-500 border-red-500/30',
  },
}

const LABEL_STATUS_TVA: Record<StatusPragTva, string> = {
  ok: 'Sub control',
  avertizare: 'Avertizare',
  depasit: 'Prag depășit',
}

type FiscalOptimizerSidebarProps = {
  analytics: CalendarAnalytics | undefined
  isLoading: boolean
}

export function FiscalOptimizerSidebar({ analytics, isLoading }: FiscalOptimizerSidebarProps) {
  const queryClient = useQueryClient()
  const [editareSold, setEditareSold] = useState(false)
  const [soldInput, setSoldInput] = useState('')

  const actualizeazaSold = useMutation({
    mutationFn: async (sold: number) => {
      await apiClient.patch('/api/v1/settings/sold-curent', { sold_curent_ron: sold })
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['calendar-analytics'] })
      setEditareSold(false)
      toast.success('Sold curent actualizat')
    },
    onError: () => {
      toast.error('Nu am putut actualiza soldul curent')
    },
  })

  if (isLoading || !analytics) {
    return (
      <div className='flex flex-col gap-4'>
        <Skeleton className='h-32 w-full' />
        <Skeleton className='h-40 w-full' />
      </div>
    )
  }

  const { bilant_dividende_t2, prag_tva, impozit_trimestrial_q2, runway } = analytics
  const stilTva = STIL_STATUS_TVA[prag_tva.status]

  return (
    <div className='flex flex-col gap-4'>
      <div className='flex items-center gap-2 text-sm font-medium text-muted-foreground'>
        <TrendingUp className='size-4' />
        Fiscal Optimizer Insights
      </div>

      <Card
        className={cn(
          'overflow-hidden',
          runway.status === 'risc'
            ? 'border-red-500/30 bg-gradient-to-br from-red-500/10 via-transparent to-transparent'
            : 'border-emerald-500/20 bg-gradient-to-br from-emerald-500/10 via-transparent to-transparent'
        )}
      >
        <CardHeader className='flex flex-row items-center justify-between space-y-0 pb-2'>
          <CardTitle className='text-sm font-medium'>
            Radar Cashflow ({runway.orizont_zile} zile)
          </CardTitle>
          <Radar className={cn('size-4', runway.status === 'risc' ? 'text-red-500' : 'text-emerald-500')} />
        </CardHeader>
        <CardContent>
          {editareSold ? (
            <div className='flex items-center gap-2'>
              <Input
                type='number'
                step='0.01'
                autoFocus
                value={soldInput}
                onChange={(event) => setSoldInput(event.target.value)}
                className='h-8'
              />
              <Button
                size='icon'
                variant='ghost'
                className='size-8 flex-none'
                disabled={actualizeazaSold.isPending}
                onClick={() => {
                  const valoare = Number(soldInput)
                  if (!Number.isNaN(valoare)) actualizeazaSold.mutate(valoare)
                }}
              >
                <Check className='size-4' />
              </Button>
              <Button
                size='icon'
                variant='ghost'
                className='size-8 flex-none'
                onClick={() => setEditareSold(false)}
              >
                <X className='size-4' />
              </Button>
            </div>
          ) : (
            <div className='flex items-center gap-2'>
              <div
                className={cn(
                  'text-2xl font-bold',
                  runway.status === 'risc' ? 'text-red-500' : 'text-emerald-500'
                )}
              >
                {ronFormatter.format(runway.sold_curent_ron)} RON sold curent
              </div>
              <Button
                size='icon'
                variant='ghost'
                className='size-6 flex-none text-muted-foreground'
                onClick={() => {
                  setSoldInput(String(runway.sold_curent_ron))
                  setEditareSold(true)
                }}
              >
                <Pencil className='size-3' />
              </Button>
            </div>
          )}
          <p className='mt-1 text-xs text-muted-foreground'>{runway.mesaj}</p>
        </CardContent>
      </Card>

      <Card className='overflow-hidden border-emerald-500/20 bg-gradient-to-br from-emerald-500/10 via-transparent to-transparent'>
        <CardHeader className='flex flex-row items-center justify-between space-y-0 pb-2'>
          <CardTitle className='text-sm font-medium'>
            Dividende Disponibile T2 (Net)
          </CardTitle>
          <PiggyBank className='size-4 text-emerald-500' />
        </CardHeader>
        <CardContent>
          <div className='text-2xl font-bold text-emerald-500'>
            {ronFormatter.format(bilant_dividende_t2.profit_net_disponibil_dividende_ron)} RON
          </div>
          <p className='mt-1 text-xs text-muted-foreground'>
            Profit brut {ronFormatter.format(bilant_dividende_t2.profit_brut_t2_ron)} RON, minus
            8% impozit reținut la sursă (
            {ronFormatter.format(bilant_dividende_t2.impozit_dividende_ron)} RON)
          </p>
        </CardContent>
      </Card>

      <FiscalSimulatorCard />

      <Card>
        <CardHeader className='flex flex-row items-center justify-between space-y-0 pb-2'>
          <CardTitle className='text-sm font-medium'>Prag de TVA (300.000 RON)</CardTitle>
          <Badge variant='outline' className={cn('gap-1', stilTva.badge)}>
            {prag_tva.status === 'ok' ? (
              <ShieldCheck className='size-3' />
            ) : (
              <AlertTriangle className='size-3' />
            )}
            {LABEL_STATUS_TVA[prag_tva.status]}
          </Badge>
        </CardHeader>
        <CardContent className='space-y-3'>
          <Progress
            value={Math.min(prag_tva.procent_atins, 100)}
            indicatorClassName={stilTva.bar}
          />
          <div className='flex items-center justify-between text-xs text-muted-foreground'>
            <span className={cn('font-semibold', stilTva.text)}>
              {prag_tva.procent_atins.toFixed(1)}% atins
            </span>
            <span>
              {ronFormatter.format(prag_tva.incasari_curente_ron)} / {ronFormatter.format(prag_tva.plafon_legal_ron)} RON
            </span>
          </div>
          <p className='text-xs text-muted-foreground'>
            Mai ai {ronFormatter.format(prag_tva.diferenta_pana_la_prag_ron)} RON până la
            înregistrarea obligatorie în scopuri de TVA.
          </p>
        </CardContent>
      </Card>

      <Card>
        <CardHeader className='pb-2'>
          <CardTitle className='text-sm font-medium'>Impozit Trimestrial Q2</CardTitle>
        </CardHeader>
        <CardContent>
          <div className='text-xl font-bold'>
            {ronFormatter.format(impozit_trimestrial_q2.suma_datorata_ron)} RON
          </div>
          <p className='mt-1 text-xs text-muted-foreground'>
            {impozit_trimestrial_q2.cota_procent}% din încasările T2 · scadent{' '}
            {impozit_trimestrial_q2.data_scadenta}
          </p>
        </CardContent>
      </Card>
    </div>
  )
}
