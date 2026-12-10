import { useState } from 'react'
import { DndContext, DragOverlay, KeyboardSensor, PointerSensor, pointerWithin, rectIntersection, useSensor, useSensors, type CollisionDetection, type DragEndEvent } from '@dnd-kit/core'
import { useTranslation } from 'react-i18next'
import { toast } from 'sonner'
import { useConfirm } from '@/components/common/confirm-provider'
import { DropZones, ZONE_PREFIX } from '@/features/deals/DropZones'
import { useAccess } from '@/hooks/useAccess'
import { useCrm, useRemoveRow, useUpdateRow } from '@/hooks/useData'
import { useLabels } from '@/hooks/useLabels'
import type { Contact, Stage } from '@/lib/types'
import { fullName } from '@/lib/utils'
import { ClientCardBody, ClientColumn } from './ClientColumn'

// The drop target is what the pointer is over (see DealBoard); keyboard drags fall back to overlap.
const underPointer: CollisionDetection = (args) => {
  const hits = pointerWithin(args)
  return hits.length ? hits : rectIntersection(args)
}

/** The Clients board of one client pipeline: drag a card to any stage, or onto the delete zone. */
export function ClientBoard({ contacts, stages, stageOf }: { contacts: Contact[]; stages: Stage[]; stageOf: (c: Contact) => string | null }) {
  const { stageById } = useCrm()
  const update = useUpdateRow('contacts')
  const remove = useRemoveRow('contacts')
  const confirm = useConfirm()
  const labels = useLabels()
  const { can } = useAccess()
  const { t } = useTranslation()
  const [activeId, setActiveId] = useState<string | null>(null)
  const sensors = useSensors(useSensor(PointerSensor, { activationConstraint: { distance: 6 } }), useSensor(KeyboardSensor))
  const active = contacts.find((c) => c.id === activeId)

  const deleteContact = async (contact: Contact) => {
    const ok = await confirm({ title: t('contacts.deleteTitle', { name: fullName(contact) }), description: t('contacts.deleteDesc'), confirmLabel: t('common.delete'), irreversible: true })
    if (ok) remove.mutate(contact.id, { onSuccess: () => toast.success(t('common.deleted')) })
  }

  const onDragEnd = ({ active: dragged, over }: DragEndEvent) => {
    setActiveId(null)
    const contact = contacts.find((c) => c.id === dragged.id)
    const target = over ? String(over.id) : ''
    if (contact && target === `${ZONE_PREFIX}delete`) return void deleteContact(contact)
    const stage = stageById.get(target)
    if (!contact || !stage || stageOf(contact) === stage.id) return
    update.mutate({ id: contact.id, patch: { stage_id: stage.id } }, {
      onSuccess: () => toast.success(t('deals.movedTo', { stage: labels.stage(stage.name) }), { description: fullName(contact) }),
    })
  }

  return (
    <DndContext sensors={sensors} collisionDetection={underPointer} onDragStart={(e) => setActiveId(String(e.active.id))} onDragEnd={onDragEnd} onDragCancel={() => setActiveId(null)}>
      <div className="-mx-[var(--gutter)] flex gap-3 overflow-x-auto px-[var(--gutter)] pb-3">
        {stages.map((stage, i) => <ClientColumn key={stage.id} stage={stage} first={i === 0} contacts={contacts.filter((c) => stageOf(c) === stage.id)} />)}
      </div>
      <DragOverlay dropAnimation={null}>{active && <ClientCardBody contact={active} overlay />}</DragOverlay>
      {active && can('contacts', 'delete') && <DropZones zones={['delete']} />}
    </DndContext>
  )
}
