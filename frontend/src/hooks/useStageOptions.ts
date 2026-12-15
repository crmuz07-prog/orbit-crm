import { useCrm } from '@/hooks/useData'
import { useLabels } from '@/hooks/useLabels'
import { stagesOf, usePipelines } from '@/hooks/usePipelines'

/** Every open stage of every pipeline as "Pipeline · Stage" — where incoming leads (Instagram, Telegram) may land. */
export function useOpenStageOptions() {
  const labels = useLabels()
  const { stages } = useCrm()
  const { pipelines } = usePipelines()
  return pipelines.flatMap((p) => stagesOf(stages, p.id).filter((s) => !s.is_won && !s.is_lost)
    .map((s) => ({ value: s.id, label: `${labels.pipeline(p.name)} · ${labels.stage(s.name)}` })))
}
