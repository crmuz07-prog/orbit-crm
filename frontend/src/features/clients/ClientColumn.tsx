import { useDraggable, useDroppable } from '@dnd-kit/core'
import { Instagram, Phone, Plus, Users } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { useNavigate } from 'react-router-dom'
import { CompanyLogo } from '@/components/common/avatars'
import { QuickAdd } from '@/features/deals/QuickAdd'
import { useEntityModal } from '@/features/entity-modal/EntityModalProvider'
import type { Rollup } from '@/features/people/useDealRollups'
import { useAccess } from '@/hooks/useAccess'
import { useLabels } from '@/hooks/useLabels'
import { STAGE_COLORS } from '@/lib/constants'
import type { Company, Stage } from '@/lib/types'
import { cn, money } from '@/lib/utils'
import { displayPhone } from '@/lib/phone'

export function ClientCardBody({ company, rollup, overlay }: { company: Company; rollup: Rollup; overlay?: boolean }) {
  const { t } = useTranslation()
  return (
    <div className={cn('rounded-xl bg-card/80 p-2.5 shadow-sm ring-1 ring-foreground/[0.06] transition-[box-shadow] dark:bg-white/[0.06]',
      overlay ? 'rotate-[1.5deg] cursor-grabbing shadow-xl ring-2 ring-primary/30' : 'hover:shadow-md hover:ring-foreground/15')}>
      <div className="flex items-center gap-2">
        <CompanyLogo name={company.name} size="xs" />
        <p className="min-w-0 truncate text-[13px] font-medium">{company.name}</p>
      </div>
      <div className="mt-1.5 flex flex-wrap items-center gap-x-3 gap-y-1 text-[11px] text-muted-foreground empty:hidden">
        {rollup.contacts > 0 && <span className="inline-flex items-center gap-1"><Users className="size-3" /> {rollup.contacts}</span>}
        {rollup.phone && <span className="inline-flex items-center gap-1 tabular-nums text-foreground/80"><Phone className="size-3" /> {displayPhone(rollup.phone)}</span>}
        {(company.instagram || rollup.instagram) && (
          <span className="inline-flex min-w-0 items-center gap-1 text-foreground/80"><Instagram className="size-3 shrink-0 text-pink-500" /> <span className="truncate">@{company.instagram || rollup.instagram}</span></span>
        )}
        {rollup.open > 0 && <span className="font-medium tabular-nums text-foreground">{t('board.openDeals', { count: rollup.open, sum: money(rollup.openAmount, undefined, true) })}</span>}
      </div>
    </div>
  )
}

function ClientCard({ company, rollup, movable }: { company: Company; rollup: Rollup; movable: boolean }) {
  const { attributes, listeners, setNodeRef, isDragging } = useDraggable({ id: company.id, disabled: !movable })
  const navigate = useNavigate()
  return (
    <div ref={setNodeRef} {...attributes} {...listeners} onClick={() => navigate(`/companies/${company.id}`)}
      className={cn('cursor-pointer', movable && 'touch-none', isDragging && 'opacity-40')}>
      <ClientCardBody company={company} rollup={rollup} />
    </div>
  )
}

interface ColumnProps {
  stage: Stage
  companies: Company[]
  rollup: (id: string) => Rollup
  first?: boolean
}

/** One stage of the Clients board — the same column as the Deals board: header, quick add, cards, "+ Add client". */
export function ClientColumn({ stage, companies, rollup, first }: ColumnProps) {
  const { setNodeRef, isOver } = useDroppable({ id: stage.id })
  const openModal = useEntityModal()
  const { t } = useTranslation()
  const labels = useLabels()
  const { can } = useAccess()
  return (
    <div className="flex w-[248px] shrink-0 flex-col">
      <div className="mb-2 px-1 text-center">
        <h3 className="truncate text-[12px] font-bold uppercase tracking-wider">{labels.stage(stage.name)}</h3>
        <p className="mt-0.5 text-xs tabular-nums text-muted-foreground">{t('board.clients', { count: companies.length })}</p>
        <div className={cn('mt-2 h-[3px] rounded-full', STAGE_COLORS[stage.color].dot)} />
        {stage.description && <p className="mt-2 text-left text-[11px] leading-snug text-muted-foreground">{stage.description}</p>}
      </div>
      <div ref={setNodeRef} className={cn('flex min-h-[120px] flex-1 flex-col gap-2 rounded-xl border border-dashed p-1.5 transition-colors duration-200',
        isOver ? 'border-primary/60 bg-primary/10' : 'glass-subtle border-solid')}>
        {first && can('companies', 'create') && <QuickAdd stage={stage} kind="clients" />}
        {companies.map((c) => <ClientCard key={c.id} company={c} rollup={rollup(c.id)} movable={can('companies', 'edit')} />)}
        {can('companies', 'create') && (
          <button onClick={() => openModal({ kind: 'company', initial: { stage_id: stage.id } })}
            className="flex h-8 items-center justify-center gap-1 rounded-lg text-xs font-medium text-muted-foreground transition hover:bg-foreground/5 hover:text-foreground">
            <Plus className="size-3.5" /> {t('board.addClient')}
          </button>
        )}
      </div>
    </div>
  )
}
