import { FileCode } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { useSagaPreview } from '../data/use-admin'

// Preview-ul XML-ului SAGA înainte de trimitere pe mail — vezi exact ce s-ar
// genera, fără să declanșezi și trimiterea prin Resend.
export function SagaPreview() {
  const { data, isLoading, refetch, isFetching } = useSagaPreview()

  return (
    <Card className='overflow-hidden'>
      <CardHeader className='flex flex-row items-center justify-between space-y-0'>
        <CardTitle className='flex items-center gap-2'>
          <FileCode className='size-4' />
          SAGA XML Preview
        </CardTitle>
        <Button size='sm' variant='outline' onClick={() => refetch()} disabled={isFetching}>
          Reîncarcă
        </Button>
      </CardHeader>
      <CardContent>
        {isLoading ? (
          <Skeleton className='h-64 w-full' />
        ) : (
          <>
            <p className='mb-2 text-xs text-muted-foreground'>{data?.numar_facturi} facturi incluse</p>
            <pre className='max-h-96 overflow-auto rounded-md bg-zinc-950 p-3 font-mono text-xs whitespace-pre-wrap text-zinc-200'>
              {data?.xml}
            </pre>
          </>
        )}
      </CardContent>
    </Card>
  )
}
