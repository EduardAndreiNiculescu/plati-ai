import { useState } from 'react'
import {
  type ColumnFiltersState,
  type SortingState,
  type VisibilityState,
  flexRender,
  getCoreRowModel,
  getFacetedRowModel,
  getFacetedUniqueValues,
  getFilteredRowModel,
  getPaginationRowModel,
  getSortedRowModel,
  useReactTable,
} from '@tanstack/react-table'
import { cn } from '@/lib/utils'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { DataTablePagination, DataTableToolbar } from '@/components/data-table'
import { type Invoice } from '../data/invoices'
import { invoicesColumns as columns } from './invoices-columns'

const statusOptions = [
  { label: 'Plătit', value: 'Platit' },
  { label: 'În așteptare aprobare BT', value: 'In asteptare aprobare BT' },
  { label: 'Eroare ANAF', value: 'Eroare ANAF' },
  { label: 'Neplătit', value: 'Neplatit' },
]

const sursaOptions = [
  { label: 'WhatsApp Bot', value: 'WhatsApp Bot' },
  { label: 'Email Direct', value: 'Email Direct' },
  { label: 'Upload Manual', value: 'Upload Manual' },
]

type DataTableProps = {
  data: Invoice[]
  newRowIds?: Set<string>
}

export function InvoicesTable({ data, newRowIds }: DataTableProps) {
  const [sorting, setSorting] = useState<SortingState>([
    { id: 'dataScadenta', desc: false },
  ])
  const [columnVisibility, setColumnVisibility] = useState<VisibilityState>({})
  const [columnFilters, setColumnFilters] = useState<ColumnFiltersState>([])
  const [globalFilter, setGlobalFilter] = useState('')

  // eslint-disable-next-line react-hooks/incompatible-library
  const table = useReactTable({
    data,
    columns,
    state: {
      sorting,
      columnVisibility,
      columnFilters,
      globalFilter,
    },
    onSortingChange: setSorting,
    onColumnVisibilityChange: setColumnVisibility,
    onColumnFiltersChange: setColumnFilters,
    onGlobalFilterChange: setGlobalFilter,
    globalFilterFn: (row, _columnId, filterValue) => {
      const furnizor = String(row.getValue('furnizor')).toLowerCase()
      const cui = String(row.getValue('cuiFurnizor')).toLowerCase()
      const client = String(row.original.numeClient ?? '').toLowerCase()
      const searchValue = String(filterValue).toLowerCase()
      return (
        furnizor.includes(searchValue) ||
        cui.includes(searchValue) ||
        client.includes(searchValue)
      )
    },
    getCoreRowModel: getCoreRowModel(),
    getFilteredRowModel: getFilteredRowModel(),
    getPaginationRowModel: getPaginationRowModel(),
    getSortedRowModel: getSortedRowModel(),
    getFacetedRowModel: getFacetedRowModel(),
    getFacetedUniqueValues: getFacetedUniqueValues(),
  })

  return (
    <div className={cn('flex flex-1 flex-col gap-4')}>
      <DataTableToolbar
        table={table}
        searchPlaceholder='Caută după furnizor sau CUI...'
        filters={[
          { columnId: 'statusPlata', title: 'Status Plată', options: statusOptions },
          { columnId: 'sursaIngestie', title: 'Sursă', options: sursaOptions },
        ]}
      />
      <div className='overflow-hidden rounded-md border'>
        <Table>
          <TableHeader>
            {table.getHeaderGroups().map((headerGroup) => (
              <TableRow key={headerGroup.id}>
                {headerGroup.headers.map((header) => (
                  <TableHead
                    key={header.id}
                    colSpan={header.colSpan}
                    className={cn(header.column.columnDef.meta?.className)}
                  >
                    {header.isPlaceholder
                      ? null
                      : flexRender(
                          header.column.columnDef.header,
                          header.getContext()
                        )}
                  </TableHead>
                ))}
              </TableRow>
            ))}
          </TableHeader>
          <TableBody>
            {table.getRowModel().rows?.length ? (
              table.getRowModel().rows.map((row) => (
                <TableRow
                  key={row.id}
                  className={cn(
                    newRowIds?.has(row.original.id) &&
                      'animate-in fade-in slide-in-from-top-2 duration-700 bg-emerald-500/10'
                  )}
                >
                  {row.getVisibleCells().map((cell) => (
                    <TableCell
                      key={cell.id}
                      className={cn(cell.column.columnDef.meta?.className)}
                    >
                      {flexRender(cell.column.columnDef.cell, cell.getContext())}
                    </TableCell>
                  ))}
                </TableRow>
              ))
            ) : (
              <TableRow>
                <TableCell colSpan={columns.length} className='h-24 text-center'>
                  Nicio factură găsită.
                </TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
      </div>
      <DataTablePagination table={table} className='mt-auto' />
    </div>
  )
}
