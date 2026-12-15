import { useCrm } from '@/hooks/useData'
import { useLabels } from '@/hooks/useLabels'
import { stagesOf, usePipelines } from '@/hooks/usePipelines'
import type { Pipeline, Stage } from '@/lib/types'

type Labels = ReturnType<typeof useLabels>

const openStages = (pipelines: Pipeline[], stages: Stage[], labels: Labels) => pipelines.flatMap((p) => stagesOf(stages, p.id)
  .filter((s) => !s.is_won && !s.is_lost).map((s) => ({ value: s.id, label: `${labels.pipeline(p.name)} · ${labels.stage(s.name)}` })))

/** Every open stage of every deal pipeline as "Pipeline · Stage" — where incoming Instagram leads may open a deal. */
export function useOpenStageOptions() {
  const labels = useLabels()
  const { stages } = useCrm()
  const { pipelines } = usePipelines()
  return openStages(pipelines, stages, labels)
}

export type BoardKind = 'clients' | 'deals'

/**
 * Where a Telegram lead lands, as section → pipeline → stage (the setting stores only the stage). An unset stage means
 * the first stage of the default client pipeline; picking a section or pipeline jumps to its first open stage.
 */
export function useLeadPlacement(stageId: string | null) {
  const { stages } = useCrm()
  const byKind: Record<BoardKind, Pipeline[]> = { clients: usePipelines('clients').pipelines, deals: usePipelines('deals').pipelines }
  const openOf = (pipelineId: string | undefined) => stagesOf(stages, pipelineId).filter((s) => !s.is_won && !s.is_lost)
  const main = (kind: BoardKind) => byKind[kind].find((p) => p.is_default) ?? byKind[kind][0]
  const chosen = stages.find((s) => s.id === stageId)
  const kind: BoardKind = chosen && byKind.deals.some((p) => p.id === chosen.pipeline_id) ? 'deals' : 'clients'
  const pipeline = chosen ? byKind[kind].find((p) => p.id === chosen.pipeline_id) : main('clients')
  return {
    kind, pipelines: byKind[kind], pipeline, stages: openOf(pipeline?.id), stage: chosen ?? openOf(pipeline?.id)[0], isDefault: !chosen,
    firstStageOf: (pipelineId: string) => openOf(pipelineId)[0]?.id,
    mainPipeline: main,
  }
}
