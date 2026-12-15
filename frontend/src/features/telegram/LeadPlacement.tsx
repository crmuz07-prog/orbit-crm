import { useTranslation } from 'react-i18next'
import { SelectField } from '@/components/common/form-fields'
import { useLabels } from '@/hooks/useLabels'
import { useLeadPlacement, type BoardKind } from '@/hooks/useStageOptions'

/** Section (Clients board or Deals) → pipeline → stage; each pick saves the resulting stage. */
export function LeadPlacement({ stageId, onChange }: { stageId: string | null; onChange: (stageId: string) => void }) {
  const { t } = useTranslation()
  const labels = useLabels()
  const place = useLeadPlacement(stageId)
  const save = (id: string | undefined) => id && id !== stageId && onChange(id)
  const pickKind = (kind: BoardKind) => { const p = place.mainPipeline(kind); if (p) save(place.firstStageOf(p.id)) }
  return (
    <div className="space-y-1">
      <div className="grid gap-3 sm:grid-cols-3">
        <SelectField label={t('tgBot.section')} value={place.kind} onChange={(v) => pickKind(v as BoardKind)}
          options={[{ value: 'clients', label: t('tgBot.sections.clients') }, { value: 'deals', label: t('tgBot.sections.deals') }]} />
        <SelectField label={t('tgBot.pipeline')} value={place.pipeline?.id ?? ''} onChange={(v) => save(place.firstStageOf(v))}
          options={place.pipelines.map((p) => ({ value: p.id, label: labels.pipeline(p.name) }))} />
        <SelectField label={t('tgBot.stage')} value={place.stage?.id ?? ''} onChange={save}
          options={place.stages.map((s) => ({ value: s.id, label: labels.stage(s.name) }))} />
      </div>
      {place.isDefault && <p className="text-xs text-muted-foreground">{t('tgBot.defaultPlace')}</p>}
    </div>
  )
}
