import { useState } from 'react'
import { DndContext, DragOverlay, KeyboardSensor, PointerSensor, pointerWithin, rectIntersection, useSensor, useSensors, type CollisionDetection, type DragEndEvent } from '@dnd-kit/core'
import { useTranslation } from 'react-i18next'
import { toast } from 'sonner'
import { useConfirm } from '@/components/common/confirm-provider'
import { DropZones, ZONE_PREFIX } from '@/features/deals/DropZones'
import { useAccess } from '@/hooks/useAccess'
import { useCrm, useRemoveRow, useUpdateRow } from '@/hooks/useData'
import { useLabels } from '@/hooks/useLabels'
import { useDealRollups } from '@/features/people/useDealRollups'
import type { Company, Stage } from '@/lib/types'
import { ClientCardBody, ClientColumn } from './ClientColumn'

// The drop target is what the pointer is over (see DealBoard); keyboard drags fall back to overlap.
const underPointer: CollisionDetection = (args) => {
  const hits = pointerWithin(args)
  return hits.length ? hits : rectIntersection(args)
}

/** The Clients board of one client pipeline: companies as cards, dragged to any stage or onto the delete zone. */
export function ClientBoard({ companies, stages, stageOf }: { companies: Company[]; stages: Stage[]; stageOf: (c: Company) => string | null }) {
  const { stageById } = useCrm()
  const update = useUpdateRow('companies')
  const remove = useRemoveRow('companies')
  const rollup = useDealRollups('company_id')
  const confirm = useConfirm()
  const labels = useLabels()
  const { can } = useAccess()
  const { t } = useTranslation()
  const [activeId, setActiveId] = useState<string | null>(null)
  const sensors = useSensors(useSensor(PointerSensor, { activationConstraint: { distance: 6 } }), useSensor(KeyboardSensor))
  const active = companies.find((c) => c.id === activeId)

  const deleteCompany = async (company: Company) => {
    const ok = await confirm({ title: t('companies.deleteTitle', { name: company.name }), description: t('companies.deleteDesc'), confirmLabel: t('common.delete'), irreversible: true })
    if (ok) remove.mutate(company.id, { onSuccess: () => toast.success(t('common.deleted')) })
  }

  const onDragEnd = ({ active: dragged, over }: DragEndEvent) => {
    setActiveId(null)
    const company = companies.find((c) => c.id === dragged.id)
    const target = over ? String(over.id) : ''
    if (company && target === `${ZONE_PREFIX}delete`) return void deleteCompany(company)
    const stage = stageById.get(target)
    if (!company || !stage || stageOf(company) === stage.id) return
    update.mutate({ id: company.id, patch: { stage_id: stage.id } }, {
      onSuccess: () => toast.success(t('deals.movedTo', { stage: labels.stage(stage.name) }), { description: company.name }),
    })
  }

  return (
    <DndContext sensors={sensors} collisionDetection={underPointer} onDragStart={(e) => setActiveId(String(e.active.id))} onDragEnd={onDragEnd} onDragCancel={() => setActiveId(null)}>
      <div className="-mx-[var(--gutter)] flex gap-3 overflow-x-auto px-[var(--gutter)] pb-3">
        {stages.map((stage, i) => <ClientColumn key={stage.id} stage={stage} first={i === 0} rollup={rollup} companies={companies.filter((c) => stageOf(c) === stage.id)} />)}
      </div>
      <DragOverlay dropAnimation={null}>{active && <ClientCardBody company={active} rollup={rollup(active.id)} overlay />}</DragOverlay>
      {active && can('companies', 'delete') && <DropZones zones={['delete']} />}
    </DndContext>
  )
}
