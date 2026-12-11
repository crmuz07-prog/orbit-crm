import { useTranslation } from 'react-i18next'
import { SelectField } from '@/components/common/form-fields'
import { useCrm } from '@/hooks/useData'
import { useLabels } from '@/hooks/useLabels'
import { stagesOf } from '@/hooks/usePipelines'
import { useClientBoard } from './useClientBoard'

/** Pipeline + stage pickers of a client company (the deal form has the same pair for deals). */
export function ClientStageFields({ value, onChange }: { value: string; onChange: (stageId: string) => void }) {
  const { t } = useTranslation()
  const { stages, stageById } = useCrm()
  const labels = useLabels()
  const board = useClientBoard()
  const pipelineId = stageById.get(value)?.pipeline_id ?? board.pipeline?.id
  return (
    <>
      <SelectField label={t('pipelines.select')} value={pipelineId ?? ''} onChange={(id) => onChange(stagesOf(stages, id)[0]?.id ?? '')}
        options={board.pipelines.map((p) => ({ value: p.id, label: labels.pipeline(p.name) }))} />
      <SelectField label={t('fields.stage')} value={value} onChange={onChange}
        options={stagesOf(stages, pipelineId).map((s) => ({ value: s.id, label: labels.stage(s.name) }))} />
    </>
  )
}
