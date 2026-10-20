import { type ColumnDef } from '@tanstack/react-table'
import { ArrowDownLeft, ArrowUpRight, MessageCircle, Mail, UploadCloud } from 'lucide-react'
import { cn } from '@/lib/utils'
import { Badge } from '@/components/ui/badge'
import { DataTableColumnHeader } from '@/components/data-table'
import { InvoiceDeductibilityCell } from './invoice-deductibility-cell'
import { InvoicePayButton } from './invoice-pay-button'
import { InvoiceQrButton } from './invoice-qr-button'
import { InvoiceReminderButton } from './invoice-reminder-button'
import { type Invoice, type StatusPlata, type SursaIngestie } from '../data/invoices'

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

const ronFormatter = new Intl.NumberFormat('ro-RO', {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
})

const statusStyles: Record<StatusPlata, string> = {
  Platit:
    'border-transparent bg-emerald-500/15 text-emerald-500 dark:text-emerald-400',
  'In asteptare aprobare BT':
    'border-transparent bg-blue-500/15 text-blue-500 dark:text-blue-400',
  'Eroare ANAF':
    'border-transparent bg-red-500/15 text-red-500 dark:text-red-400',
  Neplatit: 'border-transparent bg-muted text-muted-foreground',
}

const statusLabels: Record<StatusPlata, string> = {
  Platit: 'Plătit',
  'In asteptare aprobare BT': 'În așteptare aprobare BT',
  'Eroare ANAF': 'Eroare ANAF',
  Neplatit: 'Neplătit',
}

const stilSursa: Record<SursaIngestie, string> = {
  'WhatsApp Bot': 'border-emerald-500/30 text-emerald-500 dark:text-emerald-400',
  'Email Direct': 'border-sky-500/30 text-sky-500 dark:text-sky-400',
  'Upload Manual': 'border-violet-500/30 text-violet-500 dark:text-violet-400',
}

const iconSursa: Record<SursaIngestie, typeof MessageCircle> = {
  'WhatsApp Bot': MessageCircle,
  'Email Direct': Mail,
  'Upload Manual': UploadCloud,
}

export const invoicesColumns: ColumnDef<Invoice>[] = [
  {
    accessorKey: 'furnizor',
    header: ({ column }) => (
      <DataTableColumnHeader column={column} title='Furnizor / Client' />
    ),
    cell: ({ row }) => {
      const emisa = row.original.tipFactura === 'Emisa'
      return (
        <div className='flex flex-col'>
          <span className='font-medium'>
            {emisa ? row.original.numeClient : row.original.furnizor}
          </span>
          <span className='text-xs text-muted-foreground'>
            {row.original.numarFactura}
            {emisa && ' · emisă de noi'}
          </span>
        </div>
      )
    },
    meta: { className: 'min-w-52' },
  },
  {
    id: 'tipFactura',
    header: 'Tip',
    cell: ({ row }) => {
      const emisa = row.original.tipFactura === 'Emisa'
      return (
        <Badge
          variant='outline'
          className={cn(
            'gap-1',
            emisa
              ? 'border-teal-500/30 text-teal-500 dark:text-teal-400'
              : 'border-orange-500/30 text-orange-500 dark:text-orange-400'
          )}
        >
          {emisa ? (
            <ArrowUpRight className='size-3' />
          ) : (
            <ArrowDownLeft className='size-3' />
          )}
          {emisa ? 'Emisă' : 'Primită'}
        </Badge>
      )
    },
    enableSorting: false,
  },
  {
    id: 'categorieCheltuiala',
    header: 'Categorie',
    cell: ({ row }) => {
      const categorie = row.original.categorieCheltuiala
      if (!categorie || row.original.tipFactura === 'Emisa') return null
      return (
        <Badge variant='outline' className='border-fuchsia-500/30 text-fuchsia-500 dark:text-fuchsia-400'>
          {LABEL_CATEGORIE[categorie] ?? categorie}
        </Badge>
      )
    },
    enableSorting: false,
  },
  {
    id: 'deductibilitate',
    header: 'Deductibil',
    cell: ({ row }) => <InvoiceDeductibilityCell invoice={row.original} />,
    enableSorting: false,
  },
  {
    accessorKey: 'cuiFurnizor',
    header: ({ column }) => (
      <DataTableColumnHeader column={column} title='CUI Furnizor' />
    ),
    cell: ({ row }) => (
      <span className='font-mono text-sm'>{row.original.cuiFurnizor}</span>
    ),
  },
  {
    accessorKey: 'ibanFurnizor',
    header: 'IBAN Plată',
    cell: ({ row }) => (
      <span className='font-mono text-xs text-muted-foreground'>
        {row.original.ibanFurnizor}
      </span>
    ),
    enableSorting: false,
  },
  {
    accessorKey: 'sumaTotala',
    header: ({ column }) => (
      <DataTableColumnHeader column={column} title='Sumă Totală' />
    ),
    cell: ({ row }) => (
      <span className='font-medium tabular-nums'>
        {ronFormatter.format(row.original.sumaTotala)} RON
      </span>
    ),
  },
  {
    accessorKey: 'dataScadenta',
    header: ({ column }) => (
      <DataTableColumnHeader column={column} title='Data Scadență' />
    ),
    cell: ({ row }) => (
      <span className='tabular-nums'>{row.original.dataScadenta}</span>
    ),
  },
  {
    accessorKey: 'sursaIngestie',
    header: 'Sursă Ingestie',
    cell: ({ row }) => {
      const sursa = row.original.sursaIngestie
      const Icon = iconSursa[sursa]
      return (
        <Badge variant='outline' className={cn('gap-1', stilSursa[sursa])}>
          <Icon className='size-3' />
          {sursa}
        </Badge>
      )
    },
    filterFn: (row, id, value) => value.includes(row.getValue(id)),
  },
  {
    accessorKey: 'statusPlata',
    header: 'Status Plată',
    cell: ({ row }) => {
      const status = row.original.statusPlata
      return (
        <Badge className={cn(statusStyles[status])}>
          {statusLabels[status]}
        </Badge>
      )
    },
    filterFn: (row, id, value) => value.includes(row.getValue(id)),
  },
  {
    id: 'actiuni',
    header: 'Acțiuni',
    cell: ({ row }) => {
      const invoice = row.original
      if (invoice.statusPlata !== 'Neplatit') return null
      if (invoice.tipFactura === 'Emisa') {
        return invoice.telefonClient ? <InvoiceReminderButton invoice={invoice} /> : null
      }
      return (
        <div className='flex items-center gap-1.5'>
          <InvoiceQrButton invoice={invoice} />
          {invoice.ibanFurnizor && <InvoicePayButton invoice={invoice} />}
        </div>
      )
    },
    enableSorting: false,
  },
]
