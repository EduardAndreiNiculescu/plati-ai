import { Building2 } from 'lucide-react'
import { ConfigDrawer } from '@/components/config-drawer'
import { Header } from '@/components/layout/header'
import { Main } from '@/components/layout/main'
import { ProfileDropdown } from '@/components/profile-dropdown'
import { Search } from '@/components/search'
import { ThemeSwitch } from '@/components/theme-switch'
import { CompaniesList } from './components/companies-list'
import { OnboardDialog } from './components/onboard-dialog'
import { StalkerFiscal } from './components/stalker-fiscal'
import { TreasuryIbanWidget } from './components/treasury-iban-widget'

export function Companies() {
  return (
    <>
      <Header fixed>
        <Search className='me-auto' />
        <ThemeSwitch />
        <ConfigDrawer />
        <ProfileDropdown />
      </Header>

      <Main className='flex flex-1 flex-col gap-4 sm:gap-6'>
        <div className='flex flex-wrap items-center justify-between gap-2'>
          <div className='flex items-center gap-2'>
            <Building2 className='size-6 text-primary' />
            <div>
              <h1 className='text-2xl font-bold tracking-tight'>Management Firme</h1>
              <p className='text-muted-foreground'>
                Onboarding cu CUI, radar competitori (Stalker Fiscal) și IBAN de trezorerie.
              </p>
            </div>
          </div>
          <OnboardDialog />
        </div>

        <div className='grid grid-cols-1 gap-4 lg:grid-cols-3'>
          <div className='lg:col-span-2'>
            <StalkerFiscal />
          </div>
          <div className='flex flex-col gap-4'>
            <TreasuryIbanWidget />
          </div>
        </div>

        <CompaniesList />
      </Main>
    </>
  )
}
