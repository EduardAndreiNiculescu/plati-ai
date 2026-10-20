import { useState } from 'react'
import { AlertCircle, CalendarDays } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { ConfigDrawer } from '@/components/config-drawer'
import { Header } from '@/components/layout/header'
import { Main } from '@/components/layout/main'
import { ProfileDropdown } from '@/components/profile-dropdown'
import { Search } from '@/components/search'
import { ThemeSwitch } from '@/components/theme-switch'
import { CalendarGrid, numeLunaRo } from './components/calendar-grid'
import { DaySheet } from './components/day-sheet'
import { FiscalOptimizerSidebar } from './components/fiscal-optimizer-sidebar'
import { useCalendarAnalytics } from './data/use-calendar-analytics'
import { type EvenimentFiscal } from './data/types'

const LUNI_DISPONIBILE = [
  { an: 2026, luna: 7, label: 'Iulie 2026' },
  { an: 2026, luna: 8, label: 'August 2026' },
]

export function CashflowCalendar() {
  const [lunaSelectata, setLunaSelectata] = useState(LUNI_DISPONIBILE[0])
  const [zileSelectata, setZiuaSelectata] = useState<Date | null>(null)
  const [evenimenteZi, setEvenimenteZi] = useState<EvenimentFiscal[]>([])
  const [sheetOpen, setSheetOpen] = useState(false)

  const { data: analytics, isLoading, isError } = useCalendarAnalytics()

  function handleSelectDay(data: Date, evenimente: EvenimentFiscal[]) {
    setZiuaSelectata(data)
    setEvenimenteZi(evenimente)
    setSheetOpen(true)
  }

  return (
    <>
      <Header>
        <Search className='me-auto' />
        <ThemeSwitch />
        <ConfigDrawer />
        <ProfileDropdown />
      </Header>

      <Main className='flex flex-1 flex-col gap-4 sm:gap-6'>
        <div className='flex flex-wrap items-center gap-2'>
          <CalendarDays className='size-6 text-primary' />
          <div>
            <h1 className='text-2xl font-bold tracking-tight'>Smart Cashflow Calendar</h1>
            <p className='text-muted-foreground'>
              Obligațiile fiscale ale firmei, calculate automat pentru {numeLunaRo(
                lunaSelectata.an,
                lunaSelectata.luna
              )}.
            </p>
          </div>
        </div>

        {isError && (
          <div className='flex items-center gap-2 rounded-lg border border-red-500/30 bg-red-500/10 p-4 text-sm text-red-500'>
            <AlertCircle className='size-4 flex-none' />
            Nu m-am putut conecta la backend (
            <code className='font-mono'>/api/v1/calendar/analytics</code>). Verifică dacă
            serverul FastAPI rulează pe portul 8000.
          </div>
        )}

        <div className='grid grid-cols-1 gap-6 lg:grid-cols-3'>
          <div className='flex flex-col gap-4 lg:col-span-2'>
            <div className='flex flex-wrap items-center justify-between gap-2'>
              <div className='flex gap-2'>
                {LUNI_DISPONIBILE.map((optiune) => (
                  <Button
                    key={optiune.label}
                    size='sm'
                    variant={
                      optiune.luna === lunaSelectata.luna ? 'default' : 'outline'
                    }
                    onClick={() => setLunaSelectata(optiune)}
                  >
                    {optiune.label}
                  </Button>
                ))}
              </div>
              <div className='flex items-center gap-3 text-xs text-muted-foreground'>
                <span className='flex items-center gap-1'>
                  <span className='size-2 rounded-full bg-red-500' /> Critic
                </span>
                <span className='flex items-center gap-1'>
                  <span className='size-2 rounded-full bg-orange-500' /> Atenție
                </span>
                <span className='flex items-center gap-1'>
                  <span className='size-2 rounded-full bg-amber-500' /> Important
                </span>
              </div>
            </div>

            {isLoading ? (
              <Skeleton className='h-96 w-full' />
            ) : (
              <CalendarGrid
                an={lunaSelectata.an}
                luna={lunaSelectata.luna}
                evenimente={analytics?.evenimente ?? []}
                onSelectDay={handleSelectDay}
              />
            )}
          </div>

          <FiscalOptimizerSidebar analytics={analytics} isLoading={isLoading} />
        </div>
      </Main>

      <DaySheet
        data={zileSelectata}
        evenimente={evenimenteZi}
        open={sheetOpen}
        onOpenChange={setSheetOpen}
      />
    </>
  )
}
