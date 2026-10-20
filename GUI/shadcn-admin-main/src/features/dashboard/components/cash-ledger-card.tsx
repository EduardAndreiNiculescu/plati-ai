import { Link } from '@tanstack/react-router'
import { Wallet } from 'lucide-react'
import { useCashLedgerBalance } from '@/features/cash-ledger/data/use-cash-ledger'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'

const ronFormatter = new Intl.NumberFormat('ro-RO', {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
})

export function CashLedgerCard() {
  const { data, isLoading } = useCashLedgerBalance()

  return (
    <Link to='/cash-ledger'>
      <Card className='transition-colors hover:bg-muted/50'>
        <CardHeader>
          <CardTitle className='flex items-center gap-2'>
            <Wallet className='size-4' />
            Registru de Casă
          </CardTitle>
          <CardDescription>Sold curent, calculat live din mișcările de numerar.</CardDescription>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <Skeleton className='h-8 w-28' />
          ) : (
            <p className='text-2xl font-bold tabular-nums'>
              {ronFormatter.format(data?.sold_casa_ron ?? 0)} RON
            </p>
          )}
        </CardContent>
      </Card>
    </Link>
  )
}
