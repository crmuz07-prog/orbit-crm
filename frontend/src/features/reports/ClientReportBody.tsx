import { useQuery } from '@tanstack/react-query'
import { BarChart3 } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { EmptyState } from '@/components/common/states'
import { Card } from '@/components/ui/card'
import { KpiCards, type Kpi } from '@/features/dashboard/KpiGrid'
import { reportsApi } from '@/lib/api'
import type { ClientReport } from '@/lib/types'
import { percent } from '@/lib/utils'
import { ClientLeadList } from './ClientLeadList'
import { ReasonsPie, StageFunnel } from './ClientCharts'
import { ManagerTableCard } from './ManagerTableCard'

const count = (n: number) => String(Math.round(n))

function useKpis(k: ClientReport['kpis']): Kpi[] {
  const { t } = useTranslation()
  const share = (n: number) => (k.total ? percent((n / k.total) * 100) : '0%')
  return [
    { label: t('reports.clients.kpi.total'), value: k.total, format: count, sub: t('reports.clients.kpi.totalSub'), to: '/companies' },
    { label: t('reports.clients.rows.good'), value: k.good, format: count, sub: share(k.good) },
    { label: t('reports.clients.rows.bad'), value: k.bad, format: count, sub: share(k.bad) },
    { label: t('reports.clients.rows.overdue'), value: k.overdue, format: count, sub: t('reports.clients.kpi.todaySub', { count: k.today }), to: '/tasks', alert: k.overdue > 0 },
  ]
}

/** Reports → Clients: the client's Google Sheets reports (3.1–3.6) computed live from client cards. */
export function ClientReportBody({ pipelineId, from, to }: { pipelineId: string; from: string; to: string }) {
  const { t } = useTranslation()
  const { data, isLoading } = useQuery({ queryKey: ['reports', 'clients', pipelineId, from, to], queryFn: () => reportsApi.clients(pipelineId, from, to), placeholderData: (prev) => prev })
  const kpis = useKpis(data?.kpis ?? { total: 0, good: 0, bad: 0, overdue: 0, today: 0 })
  if (isLoading || !data) return <div className="h-64 animate-pulse rounded-2xl bg-foreground/[0.04]" />
  if (data.kpis.total === 0) return <Card><EmptyState icon={BarChart3} title={t('reports.empty')} description={t('reports.clients.emptyDesc')} /></Card>
  const table = (key: string) => data.tables.find((x) => x.key === key)
  const status = table('status')
  const reasons = table('reasons')
  const stages = table('stages')
  const fields = data.tables.filter((x) => x.key.startsWith('custom:'))
  const props = { managers: data.managers }
  return (
    <div className="space-y-3">
      <KpiCards items={kpis} />
      <div className="grid grid-cols-1 items-start gap-3 xl:grid-cols-2">
        {status && <ManagerTableCard {...props} table={status} title={t('reports.clients.status')} description={t('reports.clients.statusDesc')} />}
        {reasons && <ManagerTableCard {...props} table={reasons} title={t('reports.clients.reasons')} description={t('reports.clients.reasonsDesc')} chart={<ReasonsPie table={reasons} />} />}
      </div>
      {stages && <ManagerTableCard {...props} table={stages} title={t('reports.clients.stages')} description={t('reports.clients.stagesDesc')} chart={<StageFunnel table={stages} />} />}
      {fields.length > 0 && (
        <div className="grid grid-cols-1 items-start gap-3 xl:grid-cols-2">
          {fields.map((f) => <ManagerTableCard key={f.key} {...props} table={f} title={f.title ?? ''} />)}
        </div>
      )}
      <ClientLeadList leads={data.leads} managers={data.managers} />
    </div>
  )
}
