import { useNavigate } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { Card, CardHeader } from '@/components/ui/card'
import { displayValue, isWarning, useCustomFields } from '@/features/fields/useFields'
import { useCrm } from '@/hooks/useData'
import { useLabels } from '@/hooks/useLabels'
import { STAGE_COLORS } from '@/lib/constants'
import { displayPhone } from '@/lib/phone'
import type { ClientLead, ReportManager } from '@/lib/types'
import { cn, shortDate } from '@/lib/utils'

type Col = 'stage' | 'number' | 'created' | 'client' | 'phone' | 'note' | 'manager' | 'status' | 'reason' | 'last' | 'next'

/**
 * 3.6 — every lead of the period as in the sheet: the row tinted by its stage colour, an overdue next contact in
 * red-orange, a Sifatsiz lead without a reason in amber (to be filled in). A row opens the client card.
 */
export function ClientLeadList({ leads, managers }: { leads: ClientLead[]; managers: ReportManager[] }) {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const labels = useLabels()
  const { stageById } = useCrm()
  const fields = useCustomFields('company')
  const owner = (id: string | null) => managers.find((m) => m.id === id)?.name || t('reports.clients.noOwner')
  const col = (k: Col) => t(`reports.clients.cols.${k}` as const)
  const head = [...(['stage', 'number', 'created', 'client', 'phone'] as const).map(col), ...fields.map((f) => f.label),
    ...(['note', 'manager', 'status', 'reason', 'last', 'next'] as const).map(col)]
  const td = 'whitespace-nowrap px-3 py-2'
  return (
    <Card>
      <CardHeader title={t('reports.clients.list')} description={t('reports.clients.listDesc', { count: leads.length })} />
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="text-xs text-muted-foreground">
            <tr className="border-b border-foreground/[0.06]">
              {head.map((h, i) => <th key={`${h}-${i}`} className="whitespace-nowrap px-3 py-2 text-left font-medium">{h}</th>)}
            </tr>
          </thead>
          <tbody>
            {leads.map((lead) => {
              const stage = lead.stage_id ? stageById.get(lead.stage_id) : undefined
              return (
                <tr key={lead.id} onClick={() => navigate(`/companies/${lead.id}`)}
                  className={cn('cursor-pointer border-b border-foreground/[0.04] hover:brightness-95', stage && STAGE_COLORS[stage.color].soft)}>
                  <td className={td}>{stage ? labels.stage(stage.name) : '—'}</td>
                  <td className={cn(td, 'tabular-nums')}>{lead.number}</td>
                  <td className={cn(td, 'tabular-nums')}>{shortDate(lead.created_at)}</td>
                  <td className={cn(td, 'font-medium')}>{lead.name}{lead.contact_name && lead.contact_name !== lead.name && <span className="font-normal text-muted-foreground"> · {lead.contact_name}</span>}</td>
                  <td className={cn(td, 'tabular-nums')}>{displayPhone(lead.phone)}</td>
                  {fields.map((f) => <td key={f.id} className={cn(td, isWarning(f, lead.custom[f.key]) && 'font-medium text-rose-600 dark:text-rose-400')}>{displayValue(f, lead.custom[f.key])}</td>)}
                  <td className="max-w-64 truncate px-3 py-2" title={lead.note ?? undefined}>{lead.note}</td>
                  <td className={td}>{owner(lead.owner_id)}</td>
                  <td className={td}>{lead.lead_status ? t(`companies.leadStatuses.${lead.lead_status}`) : ''}</td>
                  <td className={cn(td, lead.reason_missing && 'bg-amber-400/30')}>{lead.reject_reason ?? (lead.reason_missing ? t('companies.reasonMissing') : '')}</td>
                  <td className={cn(td, 'tabular-nums')}>{lead.last_contact ? shortDate(lead.last_contact) : ''}</td>
                  <td className={cn(td, 'tabular-nums', lead.overdue && 'bg-orange-500/25 font-medium text-orange-800 dark:text-orange-200')}>{lead.next_contact ? shortDate(lead.next_contact) : ''}</td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </Card>
  )
}
