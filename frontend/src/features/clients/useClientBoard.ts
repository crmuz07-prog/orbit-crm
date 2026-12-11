import { useMemo } from 'react'
import { useCrm } from '@/hooks/useData'
import { useLabels } from '@/hooks/useLabels'
import { stagesOf, useCurrentPipeline, usePipelines } from '@/hooks/usePipelines'
import type { Company } from '@/lib/types'

/** Where a client company sits on the Clients board: its stage, or — when new — the default pipeline's first stage. */
export function useClientStageOf() {
  const { stages } = useCrm()
  const { pipelines } = usePipelines('clients')
  return useMemo(() => {
    const fallback = stagesOf(stages, (pipelines.find((p) => p.is_default) ?? pipelines[0])?.id)[0]?.id ?? null
    return (company: Partial<Pick<Company, 'stage_id'>>) => company.stage_id ?? fallback
  }, [stages, pipelines])
}

/** The client pipeline on screen (remembered per browser), its stages and the stage of each company. */
export function useClientBoard() {
  const current = useCurrentPipeline('clients')
  return { ...current, stageOf: useClientStageOf() }
}

/** Every client stage as "Pipeline · Stage", for pickers that span all client pipelines (the company card). */
export function useClientStageOptions() {
  const { stages } = useCrm()
  const { pipelines } = usePipelines('clients')
  const labels = useLabels()
  return useMemo(() => pipelines.flatMap((p) => stagesOf(stages, p.id).map((s) => ({
    value: s.id, label: pipelines.length > 1 ? `${labels.pipeline(p.name)} · ${labels.stage(s.name)}` : labels.stage(s.name),
  }))), [pipelines, stages, labels])
}
