import type { ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import { Card, CardHeader } from '@/components/ui/card'
import { STAGE_COLORS } from '@/lib/constants'
import type { ManagerRow, ManagerTable, ReportManager, StageColor } from '@/lib/types'
import { cn, percent } from '@/lib/utils'

/** "Sifatsiz", "Jami", "Muddati o'tgan aloqalar"… — fixed rows come as codes and read in the user's language. */
export function useRowLabel() {
  const { t } = useTranslation()
  return (row: ManagerRow): string => (row.code ? t(`reports.clients.rows.${row.code}` as const) : row.label)
}

/** One report table as in the client's sheet: label | total | each manager | share; extra rows sit under the total. */
export function ManagerTableCard({ title, description, table, managers, chart, className }: {
  title: string; description?: string; table: ManagerTable; managers: ReportManager[]; chart?: ReactNode; className?: string
}) {
  const { t } = useTranslation()
  const label = useRowLabel()
  const cell = 'px-3 py-2 text-right tabular-nums'
  return (
    <Card className={className}>
      <CardHeader title={title} description={description} />
      {chart}
      <div className="overflow-x-auto">
        <table className="w-full min-w-[520px] text-sm">
          <thead className="text-xs text-muted-foreground">
            <tr className="border-b border-foreground/[0.06]">
              <th className="px-4 py-2 text-left font-medium">{title}</th>
              <th className={cn(cell, 'font-medium')}>{t('reports.clients.total')}</th>
              {managers.map((m) => <th key={m.id ?? ''} className={cn(cell, 'font-medium')}>{m.name || t('reports.clients.noOwner')}</th>)}
              <th className={cn(cell, 'pr-4 font-medium')}>{t('reports.clients.share')}</th>
            </tr>
          </thead>
          <tbody>
            {table.rows.map((row, i) => (
              <tr key={`${row.code ?? row.label}-${i}`} className={cn('border-b border-foreground/[0.04]',
                row.kind === 'total' && 'font-semibold', row.kind === 'extra' && 'text-muted-foreground', row.kind === 'none' && 'text-muted-foreground',
                row.warn && 'bg-rose-500/[0.07] text-rose-700 dark:text-rose-300')}>
                <td className="px-4 py-2">
                  <span className="flex items-center gap-2">
                    {row.color && <span className={cn('size-2 shrink-0 rounded-full', STAGE_COLORS[row.color as StageColor]?.dot)} />}
                    <span className="min-w-0 truncate" title={label(row)}>{label(row)}</span>
                  </span>
                </td>
                <td className={cell}>{row.total}</td>
                {managers.map((m) => <td key={m.id ?? ''} className={cell}>{row.by_owner[m.id ?? ''] ?? 0}</td>)}
                <td className={cn(cell, 'pr-4')}>{row.share == null ? '' : percent(row.share)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {table.multi && <p className="px-4 py-2 text-xs text-muted-foreground">{t('reports.clients.multiNote')}</p>}
    </Card>
  )
}
