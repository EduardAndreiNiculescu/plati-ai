import { Terminal } from 'lucide-react'
import { cn } from '@/lib/utils'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { useAdminLogs } from '../data/use-admin'

const CULOARE_NIVEL: Record<string, string> = {
  ERROR: 'text-red-400',
  WARNING: 'text-amber-400',
  INFO: 'text-emerald-400',
  DEBUG: 'text-sky-400',
}

// Log Viewer stil terminal VS Code: ultimele 50 de înregistrări din tot backend-ul
// (erori CORS, crash-uri Whisper, excepții), live la fiecare 3s.
export function LogViewer() {
  const { data: logs = [] } = useAdminLogs()

  return (
    <Card className='overflow-hidden'>
      <CardHeader>
        <CardTitle className='flex items-center gap-2'>
          <Terminal className='size-4' />
          Log Viewer
        </CardTitle>
      </CardHeader>
      <CardContent>
        <div className='max-h-96 overflow-y-auto rounded-md bg-zinc-950 p-3 font-mono text-xs'>
          {logs.length === 0 ? (
            <p className='text-zinc-500'>Niciun log încă.</p>
          ) : (
            logs.map((log, index) => (
              <div key={index} className='mb-1 flex gap-2'>
                <span className='shrink-0 text-zinc-500'>
                  {new Date(log.timestamp).toLocaleTimeString('ro-RO')}
                </span>
                <span className={cn('shrink-0 font-medium', CULOARE_NIVEL[log.nivel] ?? 'text-zinc-300')}>
                  [{log.nivel}]
                </span>
                <span className='shrink-0 text-zinc-500'>{log.logger}</span>
                <span className='break-all text-zinc-200'>{log.mesaj}</span>
              </div>
            ))
          )}
        </div>
      </CardContent>
    </Card>
  )
}
