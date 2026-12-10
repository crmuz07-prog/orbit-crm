import { useDraggable, useDroppable } from '@dnd-kit/core'
import { useTranslation } from 'react-i18next'
import { useNavigate } from 'react-router-dom'
import { Handshake, Phone } from 'lucide-react'
import { PersonAvatar } from '@/components/common/avatars'
import { Tooltip } from '@/components/ui/tooltip'
import { useCrm } from '@/hooks/useData'
import type { Contact } from '@/lib/types'
import { cn, fullName, money } from '@/lib/utils'
import { isManual, STAGE_BAR, type ClientStage } from './funnel'

export function ContactCardBody({ contact, amount, overlay }: { contact: Contact; amount: number; overlay?: boolean }) {
  const { companyById } = useCrm()
  const company = contact.company_id ? companyById.get(contact.company_id) : undefined
  return (
    <div className={cn('rounded-xl bg-card/80 p-2.5 shadow-sm ring-1 ring-foreground/[0.06] dark:bg-white/[0.06]',
      overlay ? 'rotate-[1.5deg] cursor-grabbing shadow-xl ring-2 ring-primary/30' : 'hover:shadow-md hover:ring-foreground/15')}>
      <div className="flex items-center gap-2">
        <PersonAvatar name={fullName(contact)} size="xs" />
        <p className="min-w-0 truncate text-[13px] font-medium">{fullName(contact)}</p>
      </div>
      <div className="mt-1.5 flex flex-wrap items-center gap-x-3 gap-y-1 text-[11px] text-muted-foreground empty:hidden">
        {company && company.name !== fullName(contact) && <span className="min-w-0 truncate">{company.name}</span>}
        {contact.phone && <span className="inline-flex items-center gap-1"><Phone className="size-3" /> {contact.phone}</span>}
        {amount > 0 && <span className="font-medium tabular-nums text-foreground">{money(amount, undefined, true)}</span>}
      </div>
    </div>
  )
}

function ContactCard({ contact, amount, movable }: { contact: Contact; amount: number; movable: boolean }) {
  const { attributes, listeners, setNodeRef, isDragging } = useDraggable({ id: contact.id, disabled: !movable })
  const navigate = useNavigate()
  return (
    <div ref={setNodeRef} {...attributes} {...listeners} onClick={() => navigate(`/contacts/${contact.id}`)}
      className={cn('cursor-pointer', movable && 'touch-none', isDragging && 'opacity-40')}>
      <ContactCardBody contact={contact} amount={amount} />
    </div>
  )
}

interface ColumnProps {
  stage: ClientStage
  contacts: Contact[]
  amountOf: (c: Contact) => number
  /** Opportunity accepts a manual card (it opens "New deal"); other automatic columns accept nothing. */
  droppable: boolean
  editable: boolean
}

export function FunnelColumn({ stage, contacts, amountOf, droppable, editable }: ColumnProps) {
  const { setNodeRef, isOver } = useDroppable({ id: stage, disabled: !droppable })
  const { t } = useTranslation()
  const manual = isManual(stage)
  const total = contacts.reduce((sum, c) => sum + amountOf(c), 0)
  return (
    <div className="flex w-[232px] shrink-0 flex-col">
      <div className="mb-2 px-1 text-center">
        <h3 className="flex items-center justify-center gap-1 truncate text-[12px] font-bold uppercase tracking-wider">
          {t(`contacts.funnel.stages.${stage}`)}
          {!manual && <Tooltip content={t('contacts.funnel.autoHint')}><Handshake className="size-3.5 text-muted-foreground" aria-label={t('contacts.funnel.auto')} /></Tooltip>}
        </h3>
        <p className="mt-0.5 text-xs tabular-nums text-muted-foreground">
          {t('contacts.funnel.count', { count: contacts.length })}{total > 0 && ` · ${money(total, undefined, true)}`}
        </p>
        <div className={cn('mt-2 h-[3px] rounded-full', STAGE_BAR[stage])} />
      </div>
      <div ref={setNodeRef} className={cn('flex min-h-[120px] flex-1 flex-col gap-2 rounded-xl border p-1.5 transition-colors duration-200',
        isOver ? 'border-dashed border-primary/60 bg-primary/10' : 'glass-subtle')}>
        {contacts.map((c) => <ContactCard key={c.id} contact={c} amount={amountOf(c)} movable={manual && editable} />)}
        {contacts.length === 0 && <p className="py-3 text-center text-[11px] text-muted-foreground">{t(manual ? 'contacts.funnel.emptyManual' : 'contacts.funnel.emptyAuto')}</p>}
      </div>
    </div>
  )
}
