import { Badge } from '@/components/ui/badge'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { useCompanies } from '../data/use-companies'

export function CompaniesList() {
  const { data: companii = [], isLoading } = useCompanies()

  return (
    <Card>
      <CardHeader>
        <CardTitle>Firme monitorizate</CardTitle>
      </CardHeader>
      <CardContent className='space-y-2'>
        {isLoading ? (
          <>
            <Skeleton className='h-12 w-full' />
            <Skeleton className='h-12 w-full' />
          </>
        ) : companii.length === 0 ? (
          <p className='py-6 text-center text-sm text-muted-foreground'>
            Nicio firmă onboardată încă — începe cu CUI-ul tău.
          </p>
        ) : (
          companii.map((c) => (
            <div key={c.id} className='flex items-center justify-between rounded-md border p-3'>
              <div>
                <div className='flex items-center gap-2'>
                  <span className='font-medium'>{c.denumire}</span>
                  <Badge
                    variant='outline'
                    className={
                      c.tip === 'profil_propriu'
                        ? 'border-emerald-500/30 text-emerald-500'
                        : 'border-orange-500/30 text-orange-500'
                    }
                  >
                    {c.tip === 'profil_propriu' ? 'Profil propriu' : 'Competitor'}
                  </Badge>
                </div>
                <p className='text-xs text-muted-foreground'>
                  CUI {c.cui} · {c.adresa ?? 'adresă necunoscută'}
                </p>
              </div>
              <Badge variant='outline' className='text-muted-foreground'>
                {c.stare}
              </Badge>
            </div>
          ))
        )}
      </CardContent>
    </Card>
  )
}
