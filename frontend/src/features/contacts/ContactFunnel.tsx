import { useState } from 'react'
import { DndContext, DragOverlay, KeyboardSensor, PointerSensor, useSensor, useSensors, type DragEndEvent } from '@dnd-kit/core'
import { useTranslation } from 'react-i18next'
import { toast } from 'sonner'
import { useEntityModal } from '@/features/entity-modal/EntityModalProvider'
import { useAccess } from '@/hooks/useAccess'
import { useUpdateRow } from '@/hooks/useData'
import { useCurrentPipeline } from '@/hooks/usePipelines'
import type { Contact } from '@/lib/types'
import { fullName } from '@/lib/utils'
import { CLIENT_STAGES, isManual, useClientStages, type ClientStage } from './funnel'
import { ContactCardBody, FunnelColumn } from './FunnelColumn'

/**
 * Clients as a funnel: drag between the manual stages to qualify; dropping on "Opportunity" opens a new deal for the
 * person, after which the deals move them on (Customer, Repeat) — so the funnel and the deal pipeline never disagree.
 */
export function ContactFunnel({ contacts }: { contacts: Contact[] }) {
  const stages = useClientStages()
  const update = useUpdateRow('contacts')
  const openModal = useEntityModal()
  const { stages: pipelineStages } = useCurrentPipeline()
  const { can } = useAccess()
  const { t } = useTranslation()
  const [activeId, setActiveId] = useState<string | null>(null)
  const sensors = useSensors(useSensor(PointerSensor, { activationConstraint: { distance: 6 } }), useSensor(KeyboardSensor))
  const active = contacts.find((c) => c.id === activeId)
  const editable = can('contacts', 'edit')

  const openDeal = (c: Contact) => openModal({ kind: 'deal', initial: {
    title: fullName(c), contact_id: c.id, company_id: c.company_id, ...(pipelineStages[0] ? { stage_id: pipelineStages[0].id } : {}),
  } })

  const onDragEnd = ({ active: dragged, over }: DragEndEvent) => {
    setActiveId(null)
    const contact = contacts.find((c) => c.id === dragged.id)
    const target = over ? (String(over.id) as ClientStage) : null
    if (!contact || !target || stages.of(contact) === target) return
    if (target === 'opportunity') return openDeal(contact)
    if (!isManual(target)) return
    update.mutate({ id: contact.id, patch: { lead_status: target } }, {
      onSuccess: () => toast.success(t('contacts.funnel.moved', { stage: t(`contacts.funnel.stages.${target}`) }), { description: fullName(contact) }),
    })
  }

  const byStage = (stage: ClientStage) => contacts.filter((c) => stages.of(c) === stage)

  return (
    <DndContext sensors={sensors} onDragStart={(e) => setActiveId(String(e.active.id))} onDragEnd={onDragEnd} onDragCancel={() => setActiveId(null)}>
      <div className="-mx-[var(--gutter)] flex gap-3 overflow-x-auto px-[var(--gutter)] pb-3">
        {CLIENT_STAGES.map((stage) => (
          <FunnelColumn key={stage} stage={stage} editable={editable} contacts={byStage(stage)} amountOf={stages.openAmount}
            droppable={editable && (isManual(stage) || (stage === 'opportunity' && can('deals', 'create')))} />
        ))}
      </div>
      <DragOverlay dropAnimation={null}>{active && <ContactCardBody contact={active} amount={stages.openAmount(active)} overlay />}</DragOverlay>
    </DndContext>
  )
}
