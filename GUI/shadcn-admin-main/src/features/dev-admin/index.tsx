import { ShieldAlert } from 'lucide-react'
import { Header } from '@/components/layout/header'
import { Main } from '@/components/layout/main'
import { InvoiceCrudPanel } from './components/invoice-crud-panel'
import { LogViewer } from './components/log-viewer'
import { MockToggles } from './components/mock-toggles'
import { SagaPreview } from './components/saga-preview'

// Rută ascunsă — nu apare în sidebar, accesibilă doar direct pe /dev-admin.
export function DevAdmin() {
  return (
    <>
      <Header fixed>
        <div className='flex items-center gap-2 text-sm font-medium text-red-500'>
          <ShieldAlert className='size-4' />
          Panou Admin — nu e pentru utilizatori finali
        </div>
      </Header>

      <Main className='flex flex-1 flex-col gap-4 sm:gap-6'>
        <div>
          <h1 className='text-2xl font-bold tracking-tight'>/dev-admin</h1>
          <p className='text-muted-foreground'>
            Control total pentru testare și debugging în timp real — CRUD Postgres, toggle-uri
            Mock/Real, Log Viewer, preview SAGA.
          </p>
        </div>

        <div className='grid grid-cols-1 gap-4 lg:grid-cols-2'>
          <MockToggles />
          <SagaPreview />
        </div>

        <LogViewer />
        <InvoiceCrudPanel />
      </Main>
    </>
  )
}
