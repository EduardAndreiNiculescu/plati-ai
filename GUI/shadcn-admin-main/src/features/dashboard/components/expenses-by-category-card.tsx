import { PieChart } from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { useExpensesByCategory } from '../data/use-expenses-by-category'

const ronFormatter = new Intl.NumberFormat('ro-RO', {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
})

const LABEL_CATEGORIE: Record<string, string> = {
  combustibil: 'Combustibil',
  protocol: 'Protocol',
  birotica: 'Birotică',
  utilitati: 'Utilități',
  marketing: 'Marketing',
  software_abonamente: 'Software/Abonamente',
  transport_cazare: 'Transport/Cazare',
  altele: 'Altele',
}

const CULOARE_BARA = [
  'bg-fuchsia-500',
  'bg-sky-500',
  'bg-amber-500',
  'bg-emerald-500',
  'bg-violet-500',
  'bg-orange-500',
  'bg-teal-500',
  'bg-muted-foreground',
]

export function ExpensesByCategoryCard() {
  const { data: categorii = [], isLoading } = useExpensesByCategory()
  const total = categorii.reduce((sum, c) => sum + c.suma_totala_ron, 0)

  return (
    <Card>
      <CardHeader>
        <CardTitle className='flex items-center gap-2'>
          <PieChart className='size-4' />
          Cheltuieli pe categorie
        </CardTitle>
        <CardDescription>Ultimele 30 de zile, categorisite automat de AI la extragere.</CardDescription>
      </CardHeader>
      <CardContent>
        {isLoading ? (
          <div className='space-y-3'>
            <Skeleton className='h-6 w-full' />
            <Skeleton className='h-6 w-full' />
            <Skeleton className='h-6 w-full' />
          </div>
        ) : categorii.length === 0 ? (
          <p className='py-8 text-center text-sm text-muted-foreground'>
            Nicio cheltuială categorisită încă în ultimele 30 de zile.
          </p>
        ) : (
          <div className='space-y-3'>
            {categorii.map((categorie, index) => (
              <div key={categorie.categorie} className='space-y-1'>
                <div className='flex items-center justify-between text-sm'>
                  <span className='font-medium'>
                    {LABEL_CATEGORIE[categorie.categorie] ?? categorie.categorie}
                    <span className='ml-1.5 text-xs text-muted-foreground'>
                      ({categorie.numar_facturi} {categorie.numar_facturi === 1 ? 'factură' : 'facturi'})
                    </span>
                  </span>
                  <span className='tabular-nums'>{ronFormatter.format(categorie.suma_totala_ron)} RON</span>
                </div>
                <div className='h-2 w-full overflow-hidden rounded-full bg-muted'>
                  <div
                    className={`h-full rounded-full ${CULOARE_BARA[index % CULOARE_BARA.length]}`}
                    style={{
                      width: total > 0 ? `${(categorie.suma_totala_ron / total) * 100}%` : '0%',
                    }}
                  />
                </div>
              </div>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  )
}
