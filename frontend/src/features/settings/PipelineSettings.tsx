import { Handshake, Users } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { useSearchParams } from 'react-router-dom'
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs'
import type { PipelineKind } from '@/lib/types'
import { StageEditor } from './StageEditor'

const BOARDS: PipelineKind[] = ['deals', 'clients']

/**
 * Settings → Pipelines and stages: one page for every board, filtered by section. The filter is in the URL
 * (`board=clients`), so a board's "Set up pipelines" shortcut opens it already filtered.
 */
export function PipelineSettings() {
  const { t } = useTranslation()
  const [params, setParams] = useSearchParams()
  const board: PipelineKind = params.get('board') === 'clients' ? 'clients' : 'deals'
  const choose = (value: string) => setParams((p) => { const next = new URLSearchParams(p); next.set('board', value); return next }, { replace: true })
  const icon = { deals: <Handshake />, clients: <Users /> }
  return (
    <div className="space-y-3">
      <Tabs value={board} onValueChange={choose}>
        <TabsList aria-label={t('setup.pipe.board')}>
          {BOARDS.map((b) => <TabsTrigger key={b} value={b} className="gap-1.5">{icon[b]} {t(`setup.pipe.boards.${b}`)}</TabsTrigger>)}
        </TabsList>
      </Tabs>
      {/* Keyed by board: the editor's chosen pipeline and open dialogs never carry over to the other board. */}
      <StageEditor key={board} kind={board} />
    </div>
  )
}
