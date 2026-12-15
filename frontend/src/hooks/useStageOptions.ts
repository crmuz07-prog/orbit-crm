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

/**
 * Where a Telegram lead may land: Clients-board stages first (a client card, no deal), then deal stages. `fallback`
 * names the default — the first stage of the default client pipeline.
 */
export function useLeadStageOptions() {
  const labels = useLabels()
  const { stages } = useCrm()
  const clients = usePipelines('clients').pipelines
  const deals = usePipelines('deals').pipelines
  const main = clients.find((p) => p.is_default) ?? clients[0]
  const first = main ? stagesOf(stages, main.id)[0] : undefined
  return {
    options: [...openStages(clients, stages, labels), ...openStages(deals, stages, labels)],
    fallback: main && first ? `${labels.pipeline(main.name)} · ${labels.stage(first.name)}` : undefined,
  }
}
