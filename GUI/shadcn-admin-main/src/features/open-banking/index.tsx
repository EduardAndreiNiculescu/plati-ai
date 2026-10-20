import { toast } from 'sonner'
import { Landmark, RefreshCw, Wallet } from 'lucide-react'
import { ConfigDrawer } from '@/components/config-drawer'
import { Header } from '@/components/layout/header'
import { Main } from '@/components/layout/main'
import { ProfileDropdown } from '@/components/profile-dropdown'
import { Search } from '@/components/search'
import { ThemeSwitch } from '@/components/theme-switch'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import {
  useBankAccounts,
  useBankConnections,
  useBankTransactions,
  useConectBank,
  usePayments,
  useReimprospateazaStatusPlata,
  useSincronizeazaBanca,
} from './data/use-open-banking'

const ronFormatter = new Intl.NumberFormat('ro-RO', { minimumFractionDigits: 2, maximumFractionDigits: 2 })

const statusConexiuneLabel: Record<string, string> = {
  in_asteptare: 'În așteptare',
  activa: 'Activă',
  eroare: 'Eroare',
  revocata: 'Revocată',
}

const statusPlataLabel: Record<string, string> = {
  in_asteptare: 'În așteptare',
  procesare: 'În procesare',
  executata: 'Executată',
  esuata: 'Eșuată',
}

const statusPlataStyle: Record<string, string> = {
  in_asteptare: 'border-transparent bg-muted text-muted-foreground',
  procesare: 'border-transparent bg-blue-500/15 text-blue-500 dark:text-blue-400',
  executata: 'border-transparent bg-emerald-500/15 text-emerald-500 dark:text-emerald-400',
  esuata: 'border-transparent bg-red-500/15 text-red-500 dark:text-red-400',
}

export function OpenBanking() {
  const { data: conexiuni = [], isLoading: seIncarcaConexiuni } = useBankConnections()
  const { data: conturi = [], isLoading: seIncarcaConturi } = useBankAccounts()
  const { data: tranzactii = [], isLoading: seIncarcaTranzactii } = useBankTransactions()
  const { data: plati = [] } = usePayments()

  const conectare = useConectBank()
  const sincronizare = useSincronizeazaBanca()
  const refreshStatus = useReimprospateazaStatusPlata()

  function handleConectare() {
    conectare.mutate(undefined, {
      onSuccess: (data) => {
        window.open(data.connect_url, '_blank', 'noopener,noreferrer')
        toast.info('Finalizează autentificarea în tab-ul nou deschis, apoi apasă „Sincronizează”.')
      },
      onError: () => toast.error('Nu am putut porni conectarea băncii.'),
    })
  }

  function handleSincronizare(bankConnectionId: string) {
    sincronizare.mutate(bankConnectionId, {
      onSuccess: (data) => toast.success(`Sincronizat: ${data.conturi_noi} cont(uri), ${data.tranzactii_noi} tranzacție(i) noi.`),
      onError: () => toast.error('Sincronizarea a eșuat.'),
    })
  }

  function handleRefreshStatus(paymentId: string) {
    refreshStatus.mutate(paymentId, {
      onError: () => toast.error('Nu am putut verifica statusul plății.'),
    })
  }

  return (
    <>
      <Header>
        <Search className='me-auto' />
        <ThemeSwitch />
        <ConfigDrawer />
        <ProfileDropdown />
      </Header>

      <Main>
        <div className='mb-4 flex items-center justify-between'>
          <div>
            <h1 className='text-2xl font-bold tracking-tight md:text-3xl'>Open Banking</h1>
            <p className='text-muted-foreground'>
              Conturi bancare reale (Salt Edge AIS) și plăți automate către furnizori (Salt Edge PIS).
            </p>
          </div>
          <Button onClick={handleConectare} disabled={conectare.isPending}>
            <Landmark className='size-4' />
            {conectare.isPending ? 'Se pregătește...' : 'Conectează o bancă'}
          </Button>
        </div>

        <Card className='mb-4'>
          <CardHeader>
            <CardTitle>Conexiuni bancare</CardTitle>
            <CardDescription>
              După ce confirmi autentificarea în tab-ul deschis de Widget, apasă „Sincronizează”
              ca să tragem conturile și tranzacțiile.
            </CardDescription>
          </CardHeader>
          <CardContent>
            {seIncarcaConexiuni ? (
              <Skeleton className='h-16 w-full' />
            ) : conexiuni.length === 0 ? (
              <p className='py-4 text-center text-sm text-muted-foreground'>
                Nicio bancă conectată încă.
              </p>
            ) : (
              <div className='space-y-2'>
                {conexiuni.map((conexiune) => (
                  <div key={conexiune.id} className='flex items-center justify-between rounded-md border p-3'>
                    <div>
                      <p className='font-medium'>{conexiune.nume_provider ?? 'Bancă'}</p>
                      <p className='text-xs text-muted-foreground'>
                        {statusConexiuneLabel[conexiune.status]}
                        {conexiune.ultima_sincronizare &&
                          ` · ultima sincronizare ${new Date(conexiune.ultima_sincronizare).toLocaleString('ro-RO')}`}
                      </p>
                    </div>
                    <Button
                      size='sm'
                      variant='outline'
                      onClick={() => handleSincronizare(conexiune.id)}
                      disabled={sincronizare.isPending}
                    >
                      <RefreshCw className='size-3.5' />
                      Sincronizează
                    </Button>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        <div className='mb-4 grid grid-cols-1 gap-4 lg:grid-cols-3'>
          {seIncarcaConturi ? (
            <Skeleton className='h-28 w-full lg:col-span-3' />
          ) : (
            conturi.map((cont) => (
              <Card key={cont.id}>
                <CardHeader>
                  <CardTitle className='flex items-center gap-2'>
                    <Wallet className='size-4' />
                    {cont.nume ?? 'Cont bancar'}
                  </CardTitle>
                  <CardDescription className='font-mono text-xs'>{cont.iban}</CardDescription>
                </CardHeader>
                <CardContent>
                  <p className='text-2xl font-bold tabular-nums'>
                    {ronFormatter.format(cont.sold_curent)} {cont.moneda}
                  </p>
                </CardContent>
              </Card>
            ))
          )}
        </div>

        <Card className='mb-4'>
          <CardHeader>
            <CardTitle>Tranzacții recente</CardTitle>
          </CardHeader>
          <CardContent>
            {seIncarcaTranzactii ? (
              <Skeleton className='h-24 w-full' />
            ) : tranzactii.length === 0 ? (
              <p className='py-4 text-center text-sm text-muted-foreground'>Nicio tranzacție sincronizată încă.</p>
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Data</TableHead>
                    <TableHead>Descriere</TableHead>
                    <TableHead className='text-right'>Sumă</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {tranzactii.map((tx) => (
                    <TableRow key={tx.id}>
                      <TableCell>{tx.data_tranzactie}</TableCell>
                      <TableCell>{tx.descriere ?? '—'}</TableCell>
                      <TableCell className={`text-right tabular-nums ${tx.suma < 0 ? 'text-rose-500' : 'text-emerald-500'}`}>
                        {ronFormatter.format(tx.suma)} {tx.moneda}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Plăți automate (PIS)</CardTitle>
            <CardDescription>Plăți inițiate din tabelul de Facturi, prin butonul „Plătește automat”.</CardDescription>
          </CardHeader>
          <CardContent>
            {plati.length === 0 ? (
              <p className='py-4 text-center text-sm text-muted-foreground'>Nicio plată inițiată încă.</p>
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Furnizor</TableHead>
                    <TableHead>Descriere</TableHead>
                    <TableHead className='text-right'>Sumă</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead />
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {plati.map((plata) => (
                    <TableRow key={plata.id}>
                      <TableCell>{plata.nume_creditor}</TableCell>
                      <TableCell>{plata.descriere ?? '—'}</TableCell>
                      <TableCell className='text-right tabular-nums'>
                        {ronFormatter.format(plata.suma)} {plata.moneda}
                      </TableCell>
                      <TableCell>
                        <Badge className={statusPlataStyle[plata.status]}>{statusPlataLabel[plata.status]}</Badge>
                      </TableCell>
                      <TableCell>
                        {plata.status === 'in_asteptare' || plata.status === 'procesare' ? (
                          <Button size='sm' variant='outline' onClick={() => handleRefreshStatus(plata.id)}>
                            <RefreshCw className='size-3.5' />
                          </Button>
                        ) : null}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            )}
          </CardContent>
        </Card>
      </Main>
    </>
  )
}
