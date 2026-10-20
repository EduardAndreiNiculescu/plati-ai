import { useEffect, useRef, useState } from 'react'
import { format } from 'date-fns'
import { ro } from 'date-fns/locale'
import {
  AlertCircle,
  CheckSquare,
  Mic,
  MessageSquare,
  Camera,
  FilePenLine,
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
import { useLiveTasks, useToggleTask } from './data/use-live-tasks'
import { type Prioritate, type TaskItem } from './data/types'

const STIL_PRIORITATE: Record<Prioritate, string> = {
  urgent: 'border-red-500/30 text-red-500 dark:text-red-400',
  mediu: 'border-orange-500/30 text-orange-500 dark:text-orange-400',
  scazut: 'border-muted-foreground/30 text-muted-foreground',
}

const LABEL_PRIORITATE: Record<Prioritate, string> = {
  urgent: 'Urgent',
  mediu: 'Mediu',
  scazut: 'Scăzut',
}

const ICON_SURSA: Record<string, typeof Mic> = {
  voce: Mic,
  twilio_voce: Mic,
  text: MessageSquare,
  twilio_text: MessageSquare,
  screenshot: Camera,
}

const LABEL_SURSA: Record<string, string> = {
  voce: 'Mesaj vocal',
  twilio_voce: 'Mesaj vocal (WhatsApp)',
  text: 'Text',
  twilio_text: 'Text (WhatsApp)',
  screenshot: 'Screenshot',
}

export function TaskUri() {
  const { data: tasks = [], isLoading, isError } = useLiveTasks()
  const toggleTask = useToggleTask()
  const [newIds, setNewIds] = useState<Set<string>>(new Set())
  const seenIds = useRef<Set<string> | null>(null)

  useEffect(() => {
    if (tasks.length === 0) return
    const idCurente = new Set(tasks.map((task) => task.id))

    if (seenIds.current === null) {
      seenIds.current = idCurente
      return
    }

    const idNoi = tasks.filter((task) => !seenIds.current!.has(task.id)).map((task) => task.id)
    seenIds.current = idCurente

    if (idNoi.length === 0) return
    setNewIds(new Set(idNoi))
    const timeout = setTimeout(() => setNewIds(new Set()), 2500)
    return () => clearTimeout(timeout)
  }, [tasks])

  const active = tasks.filter((t) => t.status_task === 'activ')
  const done = tasks.filter((t) => t.status_task === 'finalizat')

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
          <CheckSquare className='size-6 text-primary' />
          <div>
            <h1 className='text-2xl font-bold tracking-tight'>Task-uri</h1>
            <p className='text-muted-foreground'>
              Notele vocale, screenshot-urile și mesajele text primite pe WhatsApp devin
              task-uri aici — actualizat live, la fiecare 2 secunde.
            </p>
          </div>
        </div>

        {isError && (
          <div className='flex items-center gap-2 rounded-lg border border-red-500/30 bg-red-500/10 p-4 text-sm text-red-500'>
            <AlertCircle className='size-4 flex-none' />
            Nu m-am putut conecta la backend (<code className='font-mono'>/api/v1/tasks</code>).
            Verifică dacă serverul FastAPI rulează pe portul 8000.
          </div>
        )}

        {isLoading && (
          <div className='flex flex-col gap-2'>
            <Skeleton className='h-16 w-full' />
            <Skeleton className='h-16 w-full' />
          </div>
        )}

        {!isLoading && tasks.length === 0 && !isError && (
          <div className='flex flex-col items-center gap-2 rounded-lg border border-dashed p-12 text-center text-muted-foreground'>
            <FilePenLine className='size-8' />
            <p className='font-medium text-foreground'>Niciun task încă</p>
            <p className='text-sm'>
              Trimite o notă vocală sau un mesaj text pe WhatsApp — apare aici imediat.
            </p>
          </div>
        )}

        {active.length > 0 && (
          <div className='flex flex-col gap-2'>
            <h2 className='text-sm font-medium text-muted-foreground'>
              Active ({active.length})
            </h2>
            {active.map((task) => (
              <TaskRow
                key={task.id}
                task={task}
                isNew={newIds.has(task.id)}
                onToggle={() => toggleTask.mutate(task.id)}
              />
            ))}
          </div>
        )}

        {done.length > 0 && (
          <div className='flex flex-col gap-2'>
            <h2 className='text-sm font-medium text-muted-foreground'>
              Finalizate ({done.length})
            </h2>
            {done.map((task) => (
              <TaskRow
                key={task.id}
                task={task}
                isNew={newIds.has(task.id)}
                onToggle={() => toggleTask.mutate(task.id)}
              />
            ))}
          </div>
        )}
      </Main>
    </>
  )
}

function TaskRow({
  task,
  isNew,
  onToggle,
}: {
  task: TaskItem
  isNew: boolean
  onToggle: () => void
}) {
  const done = task.status_task === 'finalizat'
  const Icon = (task.sursa && ICON_SURSA[task.sursa]) || MessageSquare

  return (
    <div
      className={cn(
        'flex items-start gap-3 rounded-lg border p-3',
        isNew && 'animate-in fade-in slide-in-from-top-2 duration-700 bg-emerald-500/10'
      )}
    >
      <button
        type='button'
        onClick={onToggle}
        className={cn(
          'mt-0.5 flex size-5 flex-none items-center justify-center rounded border transition-colors',
          done ? 'border-emerald-500 bg-emerald-500 text-white' : 'border-muted-foreground/40'
        )}
        aria-label={done ? 'Marchează ca activ' : 'Marchează ca finalizat'}
      >
        {done && <CheckSquare className='size-3.5' />}
      </button>

      <div className='flex flex-1 flex-col gap-1'>
        <div className='flex flex-wrap items-center gap-2'>
          <span className={cn('font-medium', done && 'text-muted-foreground line-through')}>
            {task.titlu_task}
          </span>
          <Badge variant='outline' className={cn('gap-1', STIL_PRIORITATE[task.prioritate])}>
            {LABEL_PRIORITATE[task.prioritate]}
          </Badge>
          {task.sursa && (
            <Badge variant='outline' className='gap-1 text-muted-foreground'>
              <Icon className='size-3' />
              {LABEL_SURSA[task.sursa] ?? task.sursa}
            </Badge>
          )}
        </div>
        {task.context_detaliat && (
          <p className='text-sm text-muted-foreground'>{task.context_detaliat}</p>
        )}
        <p className='text-xs text-muted-foreground'>
          Scadent: {format(new Date(`${task.data_limita}T00:00:00`), 'd MMM yyyy', { locale: ro })}
          {task.ora_limita && ` · ${task.ora_limita}`}
        </p>
      </div>
    </div>
  )
}
