import { useMemo } from 'react'
import { useCrm } from '@/hooks/useData'
import { stagesOf, useCurrentPipeline, usePipelines } from '@/hooks/usePipelines'
import type { Contact } from '@/lib/types'

/** Where a contact sits on the Clients board: its stage, or — for new contacts — the default pipeline's first stage. */
export function useClientStageOf() {
  const { stages } = useCrm()
  const { pipelines } = usePipelines('clients')
  return useMemo(() => {
    const fallback = stagesOf(stages, (pipelines.find((p) => p.is_default) ?? pipelines[0])?.id)[0]?.id ?? null
    return (contact: Contact) => contact.stage_id ?? fallback
  }, [stages, pipelines])
}

/** The client pipeline on screen (remembered per browser), its stages and the stage of each contact. */
export function useClientBoard() {
  const current = useCurrentPipeline('clients')
  return { ...current, stageOf: useClientStageOf() }
}
