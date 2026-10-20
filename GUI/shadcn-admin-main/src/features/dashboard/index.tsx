import { MessageCircle, PiggyBank, Landmark, ReceiptText } from 'lucide-react'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { ConfigDrawer } from '@/components/config-drawer'
import { Header } from '@/components/layout/header'
import { Main } from '@/components/layout/main'
import { ProfileDropdown } from '@/components/profile-dropdown'
import { Search } from '@/components/search'
import { ThemeSwitch } from '@/components/theme-switch'
import { financialSummary } from './data/financial-summary'
import { CashLedgerCard } from './components/cash-ledger-card'
import { ExpensesByCategoryCard } from './components/expenses-by-category-card'
import { Overview } from './components/overview'
import { RecentSales } from './components/recent-sales'

const ronFormatter = new Intl.NumberFormat('ro-RO', {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
})

export function Dashboard() {
  return (
    <>
      {/* ===== Top Heading ===== */}
      <Header>
        <Search className='me-auto' />
        <ThemeSwitch />
        <ConfigDrawer />
        <ProfileDropdown />
      </Header>

      {/* ===== Main ===== */}
      <Main>
        <div className='mb-4 flex items-center justify-between space-y-2'>
          <div>
            <h1 className='text-2xl font-bold tracking-tight'>Dashboard</h1>
            <p className='text-muted-foreground'>
              Situația financiară a firmei, actualizată automat de Plăți AI.
            </p>
          </div>
        </div>

        <div className='grid gap-4 sm:grid-cols-2 lg:grid-cols-4'>
          <Card>
            <CardHeader className='flex flex-row items-center justify-between space-y-0 pb-2'>
              <CardTitle className='text-sm font-medium'>
                Bani siguri de cheltuit
              </CardTitle>
              <PiggyBank className='h-4 w-4 text-muted-foreground' />
            </CardHeader>
            <CardContent>
              <div className='text-2xl font-bold text-emerald-500'>
                {ronFormatter.format(financialSummary.soldSigurRon)} RON
              </div>
              <p className='text-xs text-muted-foreground'>
                Sold real BT minus taxele estimate de AI
              </p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className='flex flex-row items-center justify-between space-y-0 pb-2'>
              <CardTitle className='text-sm font-medium'>
                Facturi WhatsApp Procesate
              </CardTitle>
              <MessageCircle className='h-4 w-4 text-muted-foreground' />
            </CardHeader>
            <CardContent>
              <div className='text-2xl font-bold'>
                {financialSummary.facturiWhatsappProcesateLunaAsta} Facturi
              </div>
              <p className='text-xs text-muted-foreground'>Luna asta</p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className='flex flex-row items-center justify-between space-y-0 pb-2'>
              <CardTitle className='text-sm font-medium'>
                Taxe Estimate de AI (Provizioane)
              </CardTitle>
              <ReceiptText className='h-4 w-4 text-muted-foreground' />
            </CardHeader>
            <CardContent>
              <div className='text-2xl font-bold text-amber-500'>
                {ronFormatter.format(financialSummary.taxeEstimateRon)} RON
              </div>
              <p className='text-xs text-muted-foreground'>
                TVA + impozit pe venit, recalculate automat
              </p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className='flex flex-row items-center justify-between space-y-0 pb-2'>
              <CardTitle className='text-sm font-medium'>
                Plăți în așteptare în BT
              </CardTitle>
              <Landmark className='h-4 w-4 text-muted-foreground' />
            </CardHeader>
            <CardContent>
              <div className='text-2xl font-bold text-sky-500'>
                {ronFormatter.format(financialSummary.platiInAsteptareBtRon)} RON
              </div>
              <p className='text-xs text-muted-foreground'>
                Schițe de plată trimise în Banca Transilvania
              </p>
            </CardContent>
          </Card>
        </div>

        <div className='mt-4 grid grid-cols-1 gap-4 lg:grid-cols-7'>
          <Card className='col-span-1 lg:col-span-4'>
            <CardHeader>
              <CardTitle>Evoluție Facturi (RON pe săptămână)</CardTitle>
            </CardHeader>
            <CardContent className='ps-2'>
              <Overview />
            </CardContent>
          </Card>
          <Card className='col-span-1 lg:col-span-3'>
            <CardHeader>
              <CardTitle>Facturi Recente</CardTitle>
              <CardDescription>
                Ultimele facturi procesate prin WhatsApp și Email.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <RecentSales />
            </CardContent>
          </Card>
        </div>

        <div className='mt-4 grid grid-cols-1 gap-4 lg:grid-cols-2'>
          <ExpensesByCategoryCard />
          <CashLedgerCard />
        </div>
      </Main>
    </>
  )
}
