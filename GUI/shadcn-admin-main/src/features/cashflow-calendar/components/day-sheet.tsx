import { format } from 'date-fns'
import { ro } from 'date-fns/locale'
import { AlertTriangle, Info, TriangleAlert } from 'lucide-react'
import { cn } from '@/lib/utils'
import { Badge } from '@/components/ui/badge'
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
} from '@/components/ui/sheet'
import { type EvenimentFiscal } from '../data/types'

const ronFormatter = new Intl.NumberFormat('ro-RO', {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
})

const ICON_SEVERITATE: Record<EvenimentFiscal['severitate'], typeof AlertTriangle> = {
  critic: AlertTriangle,
  atentie: TriangleAlert,
  important: Info,
}

const STIL_BADGE: Record<EvenimentFiscal['severitate'], string> = {
  critic: 'bg-red-500/15 text-red-400 border-red-500/40',
  atentie: 'bg-orange-500/15 text-orange-400 border-orange-500/40',
  important: 'bg-amber-500/15 text-amber-400 border-amber-500/40',
}

const LABEL_SEVERITATE: Record<EvenimentFiscal['severitate'], string> = {
  critic: 'Critic',
  atentie: 'Atenție',
  important: 'Important',
}

type DaySheetProps = {
  data: Date | null
  evenimente: EvenimentFiscal[]
  open: boolean
  onOpenChange: (open: boolean) => void
}

export function DaySheet({ data, evenimente, open, onOpenChange }: DaySheetProps) {
  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent className='sm:max-w-md'>
        <SheetHeader>
          <SheetTitle>
            {data ? format(data, 'd MMMM yyyy', { locale: ro }) : ''}
          </SheetTitle>
          <SheetDescription>
            {evenimente.length} obligaț
            {evenimente.length === 1 ? 'ie fiscală scadentă' : 'ii fiscale scadente'} în
            această zi.
          </SheetDescription>
        </SheetHeader>

        <div className='flex flex-col gap-3 px-4'>
          {evenimente.map((eveniment, index) => {
            const Icon = ICON_SEVERITATE[eveniment.severitate]
            return (
              <div
                key={index}
                className={cn(
                  'flex flex-col gap-2 rounded-lg border p-3',
                  STIL_BADGE[eveniment.severitate]
                )}
              >
                <div className='flex items-start justify-between gap-2'>
                  <div className='flex items-start gap-2'>
                    <Icon className='mt-0.5 size-4 flex-none' />
                    <span className='text-sm font-medium text-foreground'>
                      {eveniment.titlu}
                    </span>
                  </div>
                  <Badge variant='outline' className={STIL_BADGE[eveniment.severitate]}>
                    {LABEL_SEVERITATE[eveniment.severitate]}
                  </Badge>
                </div>
                {eveniment.suma_estimata_ron != null && (
                  <p className='text-sm font-semibold text-foreground'>
                    {ronFormatter.format(eveniment.suma_estimata_ron)} RON
                  </p>
                )}
              </div>
            )
          })}
        </div>
      </SheetContent>
    </Sheet>
  )
}
