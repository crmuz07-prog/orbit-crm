import { useDraggable, useDroppable } from '@dnd-kit/core'
import { Phone, Plus } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { useNavigate } from 'react-router-dom'
import { CompanyLogo, PersonAvatar } from '@/components/common/avatars'
import { QuickAdd } from '@/features/deals/QuickAdd'
import { useEntityModal } from '@/features/entity-modal/EntityModalProvider'
import { useAccess } from '@/hooks/useAccess'
import { useCrm } from '@/hooks/useData'
import { useLabels } from '@/hooks/useLabels'
import { STAGE_COLORS } from '@/lib/constants'
import type { Contact, Stage } from '@/lib/types'
import { cn, fullName } from '@/lib/utils'

export function ClientCardBody({ contact, overlay }: { contact: Contact; overlay?: boolean }) {
  const { companyById } = useCrm()
  const company = contact.company_id ? companyById.get(contact.company_id) : undefined
  return (
    <div className={cn('rounded-xl bg-card/80 p-2.5 shadow-sm ring-1 ring-foreground/[0.06] transition-[box-shadow] dark:bg-white/[0.06]',
      overlay ? 'rotate-[1.5deg] cursor-grabbing shadow-xl ring-2 ring-primary/30' : 'hover:shadow-md hover:ring-foreground/15')}>
      <div className="flex items-center gap-2">
        <PersonAvatar name={fullName(contact)} size="xs" />
        <p className="min-w-0 truncate text-[13px] font-medium">{fullName(contact)}</p>
      </div>
      {company && company.name !== fullName(contact) && (
        <div className="mt-1.5 flex min-w-0 items-center gap-1.5 text-xs text-muted-foreground">
          <CompanyLogo name={company.name} size="xs" /> <span className="truncate">{company.name}</span>
        </div>
      )}
      {contact.phone && <p className="mt-1 flex items-center gap-1 text-[11px] text-muted-foreground"><Phone className="size-3" /> {contact.phone}</p>}
    </div>
  )
}

function ClientCard({ contact, movable }: { contact: Contact; movable: boolean }) {
  const { attributes, listeners, setNodeRef, isDragging } = useDraggable({ id: contact.id, disabled: !movable })
  const navigate = useNavigate()
  return (
    <div ref={setNodeRef} {...attributes} {...listeners} onClick={() => navigate(`/contacts/${contact.id}`)}
      className={cn('cursor-pointer', movable && 'touch-none', isDragging && 'opacity-40')}>
      <ClientCardBody contact={contact} />
    </div>
  )
}

/** One stage of the Clients board — the same column as the Deals board: header, quick add, cards, "+ Add client". */
export function ClientColumn({ stage, contacts, first }: { stage: Stage; contacts: Contact[]; first?: boolean }) {
  const { setNodeRef, isOver } = useDroppable({ id: stage.id })
  const openModal = useEntityModal()
  const { t } = useTranslation()
  const labels = useLabels()
  const { can } = useAccess()
  return (
    <div className="flex w-[248px] shrink-0 flex-col">
      <div className="mb-2 px-1 text-center">
        <h3 className="truncate text-[12px] font-bold uppercase tracking-wider">{labels.stage(stage.name)}</h3>
        <p className="mt-0.5 text-xs tabular-nums text-muted-foreground">{t('board.clients', { count: contacts.length })}</p>
        <div className={cn('mt-2 h-[3px] rounded-full', STAGE_COLORS[stage.color].dot)} />
        {stage.description && <p className="mt-2 text-left text-[11px] leading-snug text-muted-foreground">{stage.description}</p>}
      </div>
      <div ref={setNodeRef} className={cn('flex min-h-[120px] flex-1 flex-col gap-2 rounded-xl border border-dashed p-1.5 transition-colors duration-200',
        isOver ? 'border-primary/60 bg-primary/10' : 'glass-subtle border-solid')}>
        {first && can('contacts', 'create') && <QuickAdd stage={stage} kind="clients" />}
        {contacts.map((c) => <ClientCard key={c.id} contact={c} movable={can('contacts', 'edit')} />)}
        {can('contacts', 'create') && (
          <button onClick={() => openModal({ kind: 'contact', initial: { stage_id: stage.id } })}
            className="flex h-8 items-center justify-center gap-1 rounded-lg text-xs font-medium text-muted-foreground transition hover:bg-foreground/5 hover:text-foreground">
            <Plus className="size-3.5" /> {t('board.addClient')}
          </button>
        )}
      </div>
    </div>
  )
}
