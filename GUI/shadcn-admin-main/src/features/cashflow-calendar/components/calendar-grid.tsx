import { useMemo } from 'react'
import {
  eachDayOfInterval,
  endOfMonth,
  endOfWeek,
  format,
  isSameMonth,
  isToday,
  startOfMonth,
  startOfWeek,
} from 'date-fns'
import { ro } from 'date-fns/locale'
import { cn } from '@/lib/utils'
import { type EvenimentFiscal } from '../data/types'

const ZILE_SAPTAMANA = ['Lun', 'Mar', 'Mie', 'Joi', 'Vin', 'Sâm', 'Dum']

const STIL_SEVERITATE: Record<EvenimentFiscal['severitate'], string> = {
  critic:
    'bg-red-500/15 border-red-500/60 hover:bg-red-500/25 [&_.zi-numar]:text-red-400',
  atentie:
    'bg-orange-500/15 border-orange-500/50 hover:bg-orange-500/25 [&_.zi-numar]:text-orange-400',
  important:
    'bg-amber-500/10 border-amber-500/40 hover:bg-amber-500/20 [&_.zi-numar]:text-amber-400',
}

const PUNCT_SEVERITATE: Record<EvenimentFiscal['severitate'], string> = {
  critic: 'bg-red-500',
  atentie: 'bg-orange-500',
  important: 'bg-amber-500',
}

type CalendarGridProps = {
  an: number
  luna: number // 1-12
  evenimente: EvenimentFiscal[]
  onSelectDay: (data: Date, evenimenteZi: EvenimentFiscal[]) => void
}

export function CalendarGrid({ an, luna, evenimente, onSelectDay }: CalendarGridProps) {
  const zile = useMemo(() => {
    const inceputLuna = startOfMonth(new Date(an, luna - 1, 1))
    const sfarsitLuna = endOfMonth(inceputLuna)
    return eachDayOfInterval({
      start: startOfWeek(inceputLuna, { weekStartsOn: 1 }),
      end: endOfWeek(sfarsitLuna, { weekStartsOn: 1 }),
    })
  }, [an, luna])

  const evenimentePeZi = useMemo(() => {
    const map = new Map<string, EvenimentFiscal[]>()
    for (const eveniment of evenimente) {
      const cheie = eveniment.data
      const lista = map.get(cheie) ?? []
      lista.push(eveniment)
      map.set(cheie, lista)
    }
    return map
  }, [evenimente])

  return (
    <div className='overflow-hidden rounded-lg border'>
      <div className='grid grid-cols-7 border-b bg-muted/40'>
        {ZILE_SAPTAMANA.map((zi) => (
          <div
            key={zi}
            className='p-2 text-center text-xs font-medium text-muted-foreground'
          >
            {zi}
          </div>
        ))}
      </div>
      <div className='grid grid-cols-7'>
        {zile.map((zi) => {
          const cheie = format(zi, 'yyyy-MM-dd')
          const evenimenteZi = evenimentePeZi.get(cheie) ?? []
          const inLunaCurenta = isSameMonth(zi, new Date(an, luna - 1, 1))
          const severitateMaxima = evenimenteZi.reduce<
            EvenimentFiscal['severitate'] | null
          >((acc, ev) => {
            if (ev.severitate === 'critic') return 'critic'
            if (ev.severitate === 'atentie' && acc !== 'critic') return 'atentie'
            if (!acc) return ev.severitate
            return acc
          }, null)

          return (
            <button
              key={cheie}
              type='button'
              disabled={evenimenteZi.length === 0}
              onClick={() => onSelectDay(zi, evenimenteZi)}
              className={cn(
                'flex min-h-20 flex-col gap-1 border-b border-r p-2 text-left transition-colors last:border-r-0',
                !inLunaCurenta && 'opacity-40',
                severitateMaxima && STIL_SEVERITATE[severitateMaxima],
                evenimenteZi.length === 0 && 'cursor-default'
              )}
            >
              <span
                className={cn(
                  'zi-numar text-sm font-medium',
                  isToday(zi) &&
                    'flex size-6 items-center justify-center rounded-full bg-primary text-primary-foreground'
                )}
              >
                {format(zi, 'd')}
              </span>
              <div className='flex flex-col gap-0.5'>
                {evenimenteZi.slice(0, 2).map((ev, index) => (
                  <span
                    key={index}
                    className='flex items-center gap-1 text-[10px] leading-tight text-foreground/80'
                  >
                    <span
                      className={cn(
                        'size-1.5 flex-none rounded-full',
                        PUNCT_SEVERITATE[ev.severitate]
                      )}
                    />
                    <span className='truncate'>{ev.titlu}</span>
                  </span>
                ))}
              </div>
            </button>
          )
        })}
      </div>
    </div>
  )
}

export function numeLunaRo(an: number, luna: number): string {
  return format(new Date(an, luna - 1, 1), 'LLLL yyyy', { locale: ro })
}
