import { KanbanSquare, List, Settings2 } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { Link } from 'react-router-dom'
import { useWorkspaceSession } from '@/auth/AuthProvider'
import { IconButton } from '@/components/common/icon-button'
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Tooltip } from '@/components/ui/tooltip'
import { PipelineSwitcher } from '@/features/deals/PipelineSwitcher'
import type { useClientBoard } from './useClientBoard'

export const CLIENT_VIEWS = ['board', 'list'] as const
export type ClientView = (typeof CLIENT_VIEWS)[number]

/** Board / list switch of the Clients (companies) page; on the board also the pipeline switcher and, for admins, set-up. */
export function ClientViewBar({ view, onView, board }: { view: ClientView; onView: (v: ClientView) => void; board: ReturnType<typeof useClientBoard> }) {
  const { t } = useTranslation()
  // Pipelines are workspace settings: owners and admins only, like deal pipelines.
  const canSetUp = useWorkspaceSession().role !== 'member'
  return (
    <>
      {view === 'board' && <PipelineSwitcher pipelines={board.pipelines} current={board.pipeline} onChange={board.setPipeline} />}
      {view === 'board' && canSetUp && (
        <IconButton label={t('setup.pipe.setUp')} variant="outline" asChild><Link to="/settings?s=pipelines&board=clients"><Settings2 /></Link></IconButton>
      )}
      <Tabs value={view} onValueChange={(v) => onView(v as ClientView)} className="ml-auto">
        <TabsList>
          <Tooltip content={t('contacts.funnel.title')}><TabsTrigger value="board" aria-label={t('contacts.funnel.title')}><KanbanSquare /></TabsTrigger></Tooltip>
          <Tooltip content={t('contacts.funnel.list')}><TabsTrigger value="list" aria-label={t('contacts.funnel.list')}><List /></TabsTrigger></Tooltip>
        </TabsList>
      </Tabs>
    </>
  )
}
