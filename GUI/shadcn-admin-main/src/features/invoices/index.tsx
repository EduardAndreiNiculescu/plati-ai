import { useEffect, useRef, useState } from 'react'
import { AlertCircle } from 'lucide-react'
import { ConfigDrawer } from '@/components/config-drawer'
import { Header } from '@/components/layout/header'
import { Main } from '@/components/layout/main'
import { ProfileDropdown } from '@/components/profile-dropdown'
import { Search } from '@/components/search'
import { ThemeSwitch } from '@/components/theme-switch'
import { AddInvoiceDialog } from './components/add-invoice-dialog'
import { CreateInvoiceDialog } from './components/create-invoice-dialog'
import { ExportMenu } from './components/export-menu'
import { InvoicesTable } from './components/invoices-table'
import { useLiveInvoices } from './data/use-live-invoices'

export function Invoices() {
  const { data: invoices = [], isLoading, isError, refetch } = useLiveInvoices()
  const [newRowIds, setNewRowIds] = useState<Set<string>>(new Set())
  const seenIds = useRef<Set<string> | null>(null)

  // Detectează facturile nou-apărute la fiecare poll (2s) — venite prin webhook-ul
  // Twilio sau prin upload manual — și le marchează pentru animația de fade-in.
  useEffect(() => {
    if (invoices.length === 0) return
    const idCurente = new Set(invoices.map((invoice) => invoice.id))

    if (seenIds.current === null) {
      seenIds.current = idCurente
      return
    }

    const idNoi = invoices
      .filter((invoice) => !seenIds.current!.has(invoice.id))
      .map((invoice) => invoice.id)
    seenIds.current = idCurente

    if (idNoi.length === 0) return
    setNewRowIds(new Set(idNoi))
    const timeout = setTimeout(() => setNewRowIds(new Set()), 2500)
    return () => clearTimeout(timeout)
  }, [invoices])

  return (
    <>
      <Header fixed>
        <Search className='me-auto' />
        <ThemeSwitch />
        <ConfigDrawer />
        <ProfileDropdown />
      </Header>

      <Main className='flex flex-1 flex-col gap-4 sm:gap-6'>
        <div className='flex flex-wrap items-end justify-between gap-2'>
          <div>
            <h2 className='text-2xl font-bold tracking-tight'>Facturi</h2>
            <p className='text-muted-foreground'>
              Facturi primite (WhatsApp, Email, upload) și emise către clienți —
              actualizate live, la fiecare 2 secunde.
            </p>
          </div>
          <div className='flex gap-2'>
            <ExportMenu />
            <CreateInvoiceDialog onInvoiceCreated={() => refetch()} />
            <AddInvoiceDialog onInvoiceAdded={() => refetch()} />
          </div>
        </div>

        {isError && (
          <div className='flex items-center gap-2 rounded-lg border border-red-500/30 bg-red-500/10 p-4 text-sm text-red-500'>
            <AlertCircle className='size-4 flex-none' />
            Nu m-am putut conecta la backend (<code className='font-mono'>/api/v1/invoices</code>).
            Verifică dacă serverul FastAPI rulează pe portul 8000.
          </div>
        )}

        <InvoicesTable data={invoices} newRowIds={newRowIds} />
        {isLoading && (
          <p className='text-center text-sm text-muted-foreground'>Se încarcă facturile...</p>
        )}
      </Main>
    </>
  )
}
