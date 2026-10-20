import { useEffect, useRef, useState } from 'react'
import { format } from 'date-fns'
import { ro } from 'date-fns/locale'
import {
  AlertCircle,
  Bug,
  CheckCircle2,
  FileText,
  HelpCircle,
  Inbox,
  Mic,
  MessageSquare,
  Smartphone,
  Image as ImageIcon,
  XCircle,
} from 'lucide-react'
import { cn } from '@/lib/utils'
import { Badge } from '@/components/ui/badge'
import { Skeleton } from '@/components/ui/skeleton'
import { ConfigDrawer } from '@/components/config-drawer'
import { Header } from '@/components/layout/header'
import { Main } from '@/components/layout/main'
import { ProfileDropdown } from '@/components/profile-dropdown'
import { Search } from '@/components/search'
import { ThemeSwitch } from '@/components/theme-switch'
import { useDebugLogs } from './data/use-debug-logs'
import { type DebugLogEntry, type SursaDebug, type TipDetectat } from './data/types'

const STIL_TIP: Record<TipDetectat, string> = {
  factura_pdf: 'border-sky-500/30 text-sky-500 dark:text-sky-400',
  factura_imagine: 'border-sky-500/30 text-sky-500 dark:text-sky-400',
  factura: 'border-sky-500/30 text-sky-500 dark:text-sky-400',
  voce: 'border-violet-500/30 text-violet-500 dark:text-violet-400',
  text: 'border-teal-500/30 text-teal-500 dark:text-teal-400',
  task: 'border-amber-500/30 text-amber-500 dark:text-amber-400',
  irelevant: 'border-muted-foreground/30 text-muted-foreground',
  eroare: 'border-red-500/30 text-red-500 dark:text-red-400',
  gol: 'border-muted-foreground/30 text-muted-foreground',
  necunoscut: 'border-muted-foreground/30 text-muted-foreground',
}

const ICON_TIP: Record<TipDetectat, typeof FileText> = {
  factura_pdf: FileText,
  factura_imagine: ImageIcon,
  factura: FileText,
  voce: Mic,
  text: MessageSquare,
  task: MessageSquare,
  irelevant: XCircle,
  eroare: AlertCircle,
  gol: Inbox,
  necunoscut: HelpCircle,
}

const LABEL_TIP: Record<TipDetectat, string> = {
  factura_pdf: 'Factură (PDF)',
  factura_imagine: 'Factură (poză)',
  factura: 'Factură',
  voce: 'Mesaj vocal',
  text: 'Text',
  task: 'Task',
  irelevant: 'Irelevant',
  eroare: 'Eroare procesare',
  gol: 'Gol',
  necunoscut: 'Necunoscut',
}

const LABEL_SURSA: Record<SursaDebug, string> = {
  twilio_whatsapp: 'WhatsApp (Twilio)',
  iphone_shortcut: 'Shortcut iOS',
}

const ICON_SURSA: Record<SursaDebug, typeof Smartphone> = {
  twilio_whatsapp: MessageSquare,
  iphone_shortcut: Smartphone,
}

export function Debug() {
  const { data: logs = [], isLoading, isError } = useDebugLogs()
  const [newIds, setNewIds] = useState<Set<string>>(new Set())
  const seenIds = useRef<Set<string> | null>(null)

  useEffect(() => {
    if (logs.length === 0) return
    const idCurente = new Set(logs.map((log) => log.id))

    if (seenIds.current === null) {
      seenIds.current = idCurente
      return
    }

    const idNoi = logs.filter((log) => !seenIds.current!.has(log.id)).map((log) => log.id)
    seenIds.current = idCurente

    if (idNoi.length === 0) return
    setNewIds(new Set(idNoi))
    const timeout = setTimeout(() => setNewIds(new Set()), 2500)
    return () => clearTimeout(timeout)
  }, [logs])

  return (
    <>
      <Header fixed>
        <Search className='me-auto' />
        <ThemeSwitch />
        <ConfigDrawer />
        <ProfileDropdown />
      </Header>

      <Main className='flex flex-1 flex-col gap-4 sm:gap-6'>
        <div className='flex flex-wrap items-center gap-2'>
          <Bug className='size-6 text-primary' />
          <div>
            <h1 className='text-2xl font-bold tracking-tight'>Debug</h1>
            <p className='text-muted-foreground'>
              Tot ce intră în sistem, din orice canal — WhatsApp (Sandbox Twilio) sau
              Shortcut-ul de iPhone — payload brut, ce am detectat și ce am răspuns.
              Actualizat live, la fiecare 2 secunde.
            </p>
          </div>
        </div>

        {isError && (
          <div className='flex items-center gap-2 rounded-lg border border-red-500/30 bg-red-500/10 p-4 text-sm text-red-500'>
            <AlertCircle className='size-4 flex-none' />
            Nu m-am putut conecta la backend (<code className='font-mono'>/api/v1/debug/logs</code>).
            Verifică dacă serverul FastAPI rulează pe portul 8000.
          </div>
        )}

        {isLoading && (
          <div className='flex flex-col gap-3'>
            <Skeleton className='h-24 w-full' />
            <Skeleton className='h-24 w-full' />
          </div>
        )}

        {!isLoading && logs.length === 0 && !isError && (
          <div className='flex flex-col items-center gap-2 rounded-lg border border-dashed p-12 text-center text-muted-foreground'>
            <Inbox className='size-8' />
            <p className='font-medium text-foreground'>Niciun request primit încă</p>
            <p className='text-sm'>
              Trimite un mesaj pe numărul de Sandbox Twilio sau o poză din Shortcut-ul de
              iPhone — și apare aici imediat.
            </p>
          </div>
        )}

        <div className='flex flex-col gap-3'>
          {logs.map((log) => (
            <LogCard key={log.id} log={log} isNew={newIds.has(log.id)} />
          ))}
        </div>
      </Main>
    </>
  )
}

function LogCard({ log, isNew }: { log: DebugLogEntry; isNew: boolean }) {
  const Icon = ICON_TIP[log.tip_detectat] ?? HelpCircle
  const IconSursa = ICON_SURSA[log.sursa] ?? HelpCircle

  return (
    <div
      className={cn(
        'flex flex-col gap-3 rounded-lg border p-4',
        isNew && 'animate-in fade-in slide-in-from-top-2 duration-700 bg-emerald-500/10'
      )}
    >
      <div className='flex flex-wrap items-center justify-between gap-2'>
        <div className='flex flex-wrap items-center gap-2'>
          <Badge variant='outline' className='gap-1 text-muted-foreground'>
            <IconSursa className='size-3' />
            {LABEL_SURSA[log.sursa] ?? log.sursa}
          </Badge>
          <Badge variant='outline' className={cn('gap-1', STIL_TIP[log.tip_detectat])}>
            <Icon className='size-3' />
            {LABEL_TIP[log.tip_detectat] ?? log.tip_detectat}
          </Badge>
          <span className='text-sm font-medium'>{log.from_number}</span>
          {log.succes ? (
            <CheckCircle2 className='size-4 text-emerald-500' />
          ) : (
            <AlertCircle className='size-4 text-red-500' />
          )}
        </div>
        <div className='flex items-center gap-2 text-xs text-muted-foreground'>
          {log.durata_ms != null && <span>{log.durata_ms} ms</span>}
          <span>{format(new Date(log.primit_la), 'd MMM, HH:mm:ss', { locale: ro })}</span>
        </div>
      </div>

      {log.body && (
        <div className='rounded-md bg-muted p-3 text-sm'>
          <span className='mb-1 block text-xs font-medium text-muted-foreground'>
            Body (brut)
          </span>
          {log.body}
        </div>
      )}

      {log.num_media > 0 && (
        <div className='rounded-md bg-muted p-3 text-xs text-muted-foreground'>
          <span className='mb-1 block font-medium'>
            {log.sursa === 'iphone_shortcut' ? 'Fișier primit' : 'Media primită'}
          </span>
          {log.media_url && <span className='font-mono break-all'>{log.media_url}</span>}
          <span className='mt-1 block'>Content-Type: {log.media_content_type ?? 'necunoscut'}</span>
        </div>
      )}

      {log.text_transcris && (
        <div className='rounded-md border border-violet-500/30 bg-violet-500/10 p-3 text-sm'>
          <span className='mb-1 block text-xs font-medium text-violet-500 dark:text-violet-400'>
            Transcriere Whisper
          </span>
          {log.text_transcris}
        </div>
      )}

      {log.mesaj_confirmare && (
        <div className='rounded-md border border-emerald-500/30 bg-emerald-500/10 p-3 text-sm'>
          <span className='mb-1 block text-xs font-medium text-emerald-500 dark:text-emerald-400'>
            {log.sursa === 'iphone_shortcut' ? 'Răspuns API' : 'Răspuns trimis pe WhatsApp'}
          </span>
          {log.mesaj_confirmare}
        </div>
      )}

      {log.eroare && (
        <div className='rounded-md border border-red-500/30 bg-red-500/10 p-3 text-sm text-red-500'>
          <span className='mb-1 block text-xs font-medium'>Eroare</span>
          {log.eroare}
        </div>
      )}
    </div>
  )
}
