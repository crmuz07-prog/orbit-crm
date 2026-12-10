import { useState, type FormEvent } from 'react'
import { Plus } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { toast } from 'sonner'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { useCreateRow } from '@/hooks/useData'
import type { PipelineKind, Stage } from '@/lib/types'

/**
 * amoCRM "Быстрое добавление" at the top of a board's first column: a deal with a name and an amount, or a client with
 * a name and a phone, straight into that stage.
 */
export function QuickAdd({ stage, kind = 'deals' }: { stage: Stage; kind?: PipelineKind }) {
  const { t } = useTranslation()
  const createDeal = useCreateRow('deals')
  const createContact = useCreateRow('contacts')
  const [open, setOpen] = useState(false)
  const [title, setTitle] = useState('')
  const [extra, setExtra] = useState('')
  const deals = kind === 'deals'
  const busy = createDeal.isPending || createContact.isPending

  const submit = (e: FormEvent) => {
    e.preventDefault()
    if (!title.trim()) return
    const done = () => { toast.success(t('common.created', { entity: t(deals ? 'entity.deal' : 'entity.contact') })); setTitle(''); setExtra(''); setOpen(false) }
    if (deals) createDeal.mutate({ title: title.trim(), amount: Number(extra) || 0, stage_id: stage.id }, { onSuccess: done })
    else createContact.mutate({ first_name: title.trim(), phone: extra.trim() || null, stage_id: stage.id }, { onSuccess: done })
  }

  if (!open) {
    return (
      <button onClick={() => setOpen(true)} className="flex h-10 w-full items-center justify-center gap-1.5 rounded-lg border border-dashed border-foreground/15 text-xs font-medium text-muted-foreground transition hover:border-primary/40 hover:text-foreground">
        <Plus className="size-3.5" /> {t('board.quickAdd')}
      </button>
    )
  }
  return (
    <form onSubmit={submit} onKeyDown={(e) => e.key === 'Escape' && setOpen(false)} className="space-y-2 rounded-lg border border-primary/30 p-2">
      <Input autoFocus value={title} onChange={(e) => setTitle(e.target.value)} placeholder={t(deals ? 'board.quickTitle' : 'board.quickName')} className="h-8" />
      {deals
        ? <Input type="number" min={0} value={extra} onChange={(e) => setExtra(e.target.value)} placeholder={t('board.quickAmount')} className="h-8" />
        : <Input type="tel" value={extra} onChange={(e) => setExtra(e.target.value)} placeholder={t('board.quickPhone')} className="h-8" />}
      <div className="flex justify-end gap-1.5">
        <Button type="button" size="sm" variant="ghost" onClick={() => setOpen(false)}>{t('common.cancel')}</Button>
        <Button type="submit" size="sm" disabled={busy}>{t('common.add')}</Button>
      </div>
    </form>
  )
}
