import { useState } from 'react'
import { toast } from 'sonner'
import { Wallet, ArrowDownCircle, ArrowUpCircle } from 'lucide-react'
import { ConfigDrawer } from '@/components/config-drawer'
import { Header } from '@/components/layout/header'
import { Main } from '@/components/layout/main'
import { ProfileDropdown } from '@/components/profile-dropdown'
import { Search } from '@/components/search'
import { ThemeSwitch } from '@/components/theme-switch'
import { Button } from '@/components/ui/button'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Skeleton } from '@/components/ui/skeleton'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import {
  type TipMiscareCasa,
  useAdaugaMiscareCasa,
  useCashLedgerBalance,
  useCashLedgerList,
} from './data/use-cash-ledger'

const ronFormatter = new Intl.NumberFormat('ro-RO', {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
})

export function CashLedger() {
  const { data: balanta, isLoading: seIncarcaSold } = useCashLedgerBalance()
  const { data: miscari = [], isLoading: seIncarcaLista } = useCashLedgerList()
  const adaugaMiscare = useAdaugaMiscareCasa()

  const [suma, setSuma] = useState('')
  const [tip, setTip] = useState<TipMiscareCasa>('plata')
  const [descriere, setDescriere] = useState('')

  function handleSubmit(event: React.FormEvent) {
    event.preventDefault()
    const sumaNumerica = Number(suma)
    if (!sumaNumerica || sumaNumerica <= 0) {
      toast.error('Introdu o sumă validă.')
      return
    }
    adaugaMiscare.mutate(
      { suma_ron: sumaNumerica, tip, descriere: descriere || undefined },
      {
        onSuccess: (rezultat) => {
          toast.success(rezultat.mesaj)
          setSuma('')
          setDescriere('')
        },
        onError: () => toast.error('Nu am putut înregistra mișcarea.'),
      }
    )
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
            <h1 className='text-2xl font-bold tracking-tight md:text-3xl'>
              Registru de Casă
            </h1>
            <p className='text-muted-foreground'>
              Mișcări de numerar (nu prin bancă) — raportate din WhatsApp sau adăugate aici manual.
            </p>
          </div>
        </div>

        <div className='grid grid-cols-1 gap-4 lg:grid-cols-3'>
          <Card>
            <CardHeader>
              <CardTitle className='flex items-center gap-2'>
                <Wallet className='size-4' />
                Sold curent
              </CardTitle>
              <CardDescription>Calculat live din toate mișcările.</CardDescription>
            </CardHeader>
            <CardContent>
              {seIncarcaSold ? (
                <Skeleton className='h-10 w-32' />
              ) : (
                <p className='text-3xl font-bold tabular-nums'>
                  {ronFormatter.format(balanta?.sold_casa_ron ?? 0)} RON
                </p>
              )}
            </CardContent>
          </Card>

          <Card className='lg:col-span-2'>
            <CardHeader>
              <CardTitle>Adaugă mișcare manuală</CardTitle>
              <CardDescription>
                Echivalentul comenzii pe WhatsApp (ex: „Am plătit 80 de lei din casă pentru curier”).
              </CardDescription>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleSubmit} className='flex flex-col gap-4 sm:flex-row sm:items-end'>
                <div className='flex-1 space-y-2'>
                  <Label htmlFor='suma'>Sumă (RON)</Label>
                  <Input
                    id='suma'
                    type='number'
                    step='0.01'
                    min='0'
                    placeholder='80'
                    value={suma}
                    onChange={(e) => setSuma(e.target.value)}
                  />
                </div>
                <div className='w-full space-y-2 sm:w-40'>
                  <Label>Tip</Label>
                  <Select value={tip} onValueChange={(v) => setTip(v as TipMiscareCasa)}>
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value='plata'>Plată</SelectItem>
                      <SelectItem value='incasare'>Încasare</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                <div className='flex-1 space-y-2'>
                  <Label htmlFor='descriere'>Descriere (opțional)</Label>
                  <Input
                    id='descriere'
                    placeholder='curier, materiale birou...'
                    value={descriere}
                    onChange={(e) => setDescriere(e.target.value)}
                  />
                </div>
                <Button type='submit' disabled={adaugaMiscare.isPending}>
                  Adaugă
                </Button>
              </form>
            </CardContent>
          </Card>
        </div>

        <Card className='mt-4'>
          <CardHeader>
            <CardTitle>Istoric mișcări</CardTitle>
          </CardHeader>
          <CardContent>
            {seIncarcaLista ? (
              <div className='space-y-2'>
                <Skeleton className='h-8 w-full' />
                <Skeleton className='h-8 w-full' />
                <Skeleton className='h-8 w-full' />
              </div>
            ) : miscari.length === 0 ? (
              <p className='py-8 text-center text-sm text-muted-foreground'>
                Nicio mișcare de casă înregistrată încă.
              </p>
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Data</TableHead>
                    <TableHead>Tip</TableHead>
                    <TableHead>Descriere</TableHead>
                    <TableHead>Sursă</TableHead>
                    <TableHead className='text-right'>Sumă</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {miscari.map((miscare) => (
                    <TableRow key={miscare.id}>
                      <TableCell className='whitespace-nowrap'>
                        {new Date(miscare.creat_la).toLocaleString('ro-RO')}
                      </TableCell>
                      <TableCell>
                        {miscare.tip === 'incasare' ? (
                          <span className='inline-flex items-center gap-1 text-emerald-600'>
                            <ArrowUpCircle className='size-4' /> Încasare
                          </span>
                        ) : (
                          <span className='inline-flex items-center gap-1 text-rose-600'>
                            <ArrowDownCircle className='size-4' /> Plată
                          </span>
                        )}
                      </TableCell>
                      <TableCell>{miscare.descriere || '—'}</TableCell>
                      <TableCell className='text-muted-foreground'>{miscare.sursa}</TableCell>
                      <TableCell className='text-right tabular-nums'>
                        {miscare.tip === 'incasare' ? '+' : '-'}
                        {ronFormatter.format(miscare.suma_ron)} RON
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
