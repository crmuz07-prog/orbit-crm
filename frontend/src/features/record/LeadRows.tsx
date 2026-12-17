import { useTranslation } from 'react-i18next'
import { useReasons } from '@/features/fields/useFields'
import type { Company } from '@/lib/types'
import { cn } from '@/lib/utils'
import { InlineField } from './InlineField'
import type { Patch } from './RecordDraft'

type Save = (field: 'lead_status' | 'reject_reason' | 'lost_reason') => (value: string) => Patch | null

/**
 * A client card as a lead: Sifatli / Sifatsiz, the rejection reason (from the client list; amber while a Sifatsiz lead
 * has none — the report needs it) and the free note.
 */
export function LeadRows({ company, readOnly, save, inReasonStage }: { company: Company; readOnly: boolean; save: Save; inReasonStage: boolean }) {
  const { t } = useTranslation()
  const reasons = useReasons('clients').map((r) => r.name)
  const current = company.reject_reason
  const options = [...new Set([...reasons, ...(current ? [current] : [])])].map((r) => ({ value: r, label: r }))
  const bad = company.lead_status === 'bad'
  const statusLabel = company.lead_status ? t(`companies.leadStatuses.${company.lead_status}`) : undefined
  return (
    <>
      <InlineField label={t('companies.leadStatus')} name="lead_status" raw={company.lead_status ?? ''} display={statusLabel} readOnly={readOnly}
        editor={{ kind: 'select', emptyLabel: '—', options: (['good', 'bad'] as const).map((v) => ({ value: v, label: t(`companies.leadStatuses.${v}`) })) }}
        toPatch={save('lead_status')} />
      {(bad || current || inReasonStage) && (
        <InlineField label={t('companies.rejectReason')} name="reject_reason" raw={current ?? ''} readOnly={readOnly}
          display={current ?? <span className={cn(bad && 'rounded bg-amber-500/15 px-1.5 py-0.5 text-amber-700 dark:text-amber-300')}>{bad ? t('companies.reasonMissing') : ''}</span>}
          editor={{ kind: 'select', emptyLabel: '—', options }} toPatch={save('reject_reason')} />
      )}
      {(company.lost_reason || inReasonStage) && (
        <InlineField label={t('companies.lostReason')} name="lost_reason" raw={company.lost_reason ?? ''} editor={{ kind: 'textarea' }} readOnly={readOnly} toPatch={save('lost_reason')} />
      )}
    </>
  )
}
