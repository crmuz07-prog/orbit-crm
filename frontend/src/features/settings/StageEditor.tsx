import { useState } from 'react'
import { Plus } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Card, CardHeader } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { useCrm, useUpdateRow } from '@/hooks/useData'
import { stagesOf, useCurrentPipeline, usePipelines } from '@/hooks/usePipelines'
import { useClientStageOf } from '@/features/clients/useClientBoard'
import type { PipelineKind, Stage } from '@/lib/types'
import { PipelineTabs } from './PipelineTabs'
import { StageDialog } from './StageDialog'
import { StageList } from './StageList'

/**
 * Settings → Pipelines and stages (Pipedrive / amoCRM): pipelines as tabs, the chosen pipeline's stages as a readable
 * list — drag to reorder, click to edit in a dialog that explains every field; won / lost stay at the end.
 */
export function StageEditor({ kind = 'deals' }: { kind?: PipelineKind }) {
  const { t } = useTranslation()
  const { stages, deals, companies, stageById } = useCrm()
  const { pipeline, pipelines, setPipeline } = useCurrentPipeline(kind)
  const actions = usePipelines(kind)
  const clientStageOf = useClientStageOf()
  const update = useUpdateRow('pipeline_stages')
  const [adding, setAdding] = useState(false)
  const ordered = stagesOf(stages, pipeline?.id)
  // Client pipelines have no final stages: a reason stage ("Mos emas") is ordered with the others.
  const final = (s: Stage) => kind === 'deals' && (s.is_won || s.is_lost)
  const open = ordered.filter((s) => !final(s))
  const closed = ordered.filter(final)
  // Deals on deal pipelines, client companies on client pipelines — the editor counts what lives in each stage.
  const stageIds = kind === 'deals' ? deals.map((d) => d.stage_id) : companies.map((c) => clientStageOf(c))
  const recordCount = (s: Stage) => stageIds.filter((id) => id === s.id).length
  const pipelineRecords = (id: string) => stageIds.filter((sid) => sid && stageById.get(sid)?.pipeline_id === id).length

  // Positions are rewritten as a dense sequence: working stages first, final stages last.
  const persistOrder = (list: Stage[]) => list.forEach((s, position) => s.position !== position && update.mutate({ id: s.id, patch: { position } }))

  return (
    <Card>
      <CardHeader title={t('setup.nav.pipelines')} description={t(kind === 'deals' ? 'setup.pipe.desc' : 'setup.pipe.clientDesc')}
        action={pipeline && <Button size="sm" onClick={() => setAdding(true)}><Plus /> {t('setup.stage.add')}</Button>} />
      {/* A cold API can take a while: show where the pipelines will be, never a false "no stages yet". */}
      {actions.isLoading ? <div className="space-y-2 px-4 py-3" aria-busy="true">{[0, 1, 2].map((i) => <Skeleton key={i} className="h-9 rounded-lg" />)}</div> : <>
      <PipelineTabs pipelines={pipelines} current={pipeline} recordCount={pipelineRecords} onSelect={setPipeline} actions={actions} />
      <StageList kind={kind} open={open} closed={closed} recordCount={recordCount} onReorder={(list) => persistOrder([...list, ...closed])} />
      </>}
      {adding && pipeline && (
        <StageDialog kind={kind} open onOpenChange={setAdding} pipelineId={pipeline.id} position={open.length}
          onCreated={(created) => persistOrder([...open, created, ...closed])} />
      )}
    </Card>
  )
}
