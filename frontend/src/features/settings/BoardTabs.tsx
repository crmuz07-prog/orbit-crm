import { Handshake, Users } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { useSearchParams } from 'react-router-dom'
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs'
import type { PipelineKind } from '@/lib/types'

const BOARDS: PipelineKind[] = ['deals', 'clients']

/** The Deals / Clients section a settings page is filtered by — kept in the URL (`board=clients`) for shortcuts. */
export function useBoard(): [PipelineKind, (board: string) => void] {
  const [params, setParams] = useSearchParams()
  const board: PipelineKind = params.get('board') === 'clients' ? 'clients' : 'deals'
  const choose = (value: string) => setParams((p) => { const next = new URLSearchParams(p); next.set('board', value); return next }, { replace: true })
  return [board, choose]
}

export function BoardTabs({ board, onChange }: { board: PipelineKind; onChange: (board: string) => void }) {
  const { t } = useTranslation()
  const icon = { deals: <Handshake />, clients: <Users /> }
  return (
    <Tabs value={board} onValueChange={onChange}>
      <TabsList aria-label={t('setup.pipe.board')}>
        {BOARDS.map((b) => <TabsTrigger key={b} value={b} className="gap-1.5">{icon[b]} {t(`setup.pipe.boards.${b}`)}</TabsTrigger>)}
      </TabsList>
    </Tabs>
  )
}
