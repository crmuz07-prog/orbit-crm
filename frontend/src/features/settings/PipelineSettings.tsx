import type { ReactNode } from 'react'
import { BoardTabs, useBoard } from './BoardTabs'
import { StageEditor } from './StageEditor'

/**
 * Settings → Pipelines and stages: one page for every board, filtered by section. The filter is in the URL
 * (`board=clients`), so a board's "Set up pipelines" shortcut opens it already filtered.
 */
export function PipelineSettings() {
  const [board, choose] = useBoard()
  return (
    <div className="space-y-3">
      <BoardTabs board={board} onChange={choose} />
      {/* Keyed by board: the editor's chosen pipeline and open dialogs never carry over to the other board. */}
      <StageEditor key={board} kind={board} />
    </div>
  )
}

/** Settings → Fields / Lost reasons: deal fields and reasons, or the client cards' ones (Paket turi, Hajmi, Sifatsiz reasons). */
export function BoardSplit({ render }: { render: (board: 'deals' | 'clients') => ReactNode }) {
  const [board, choose] = useBoard()
  return (
    <div className="space-y-3">
      <BoardTabs board={board} onChange={choose} />
      {render(board)}
    </div>
  )
}
