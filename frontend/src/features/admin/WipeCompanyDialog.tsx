import { useState, type FormEvent } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Eraser, Trash2 } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { TextField } from '@/components/common/form-fields'
import { Button } from '@/components/ui/button'
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { Skeleton } from '@/components/ui/skeleton'
import { adminApi } from '@/lib/api'
import { approveWrites } from '@/lib/write-guard'
import type { PlatformCompany, RecordCounts } from '@/lib/types'
import type { AdminActions } from './useAdmin'

/** `clear` deletes the company's CRM records; `remove` deletes the company itself too. */
export type WipeMode = 'clear' | 'remove'
export interface WipeTarget { company: PlatformCompany; mode: WipeMode }

const KINDS = ['contacts', 'companies', 'deals', 'activities', 'leads', 'events'] as const satisfies readonly (keyof RecordCounts)[]

function Counts({ counts }: { counts: RecordCounts }) {
  const { t } = useTranslation()
  const shown = KINDS.filter((k) => counts[k] > 0)
  if (!shown.length) return <p className="text-sm text-muted-foreground">{t('admin.clear.nothing')}</p>
  return (
    <ul className="glass-subtle space-y-1 rounded-xl px-4 py-2 text-sm">
      {shown.map((k) => (
        <li key={k} className="flex justify-between gap-3"><span>{t(`admin.clear.${k}`)}</span><span className="font-medium tabular-nums">{counts[k]}</span></li>
      ))}
    </ul>
  )
}

function Consequences({ mode }: { mode: WipeMode }) {
  const { t } = useTranslation()
  if (mode === 'remove') return <p className="text-xs text-muted-foreground">{t('admin.remove.alsoDeletes')} {t('admin.remove.keeps')} {t('common.cannotUndo')}</p>
  return <p className="text-xs text-muted-foreground"><span className="font-medium text-foreground">{t('admin.clear.keeps')}:</span> {t('admin.clear.keepsList')}. {t('common.cannotUndo')}</p>
}

/** Type-the-name confirmation (GitHub / HubSpot style) before wiping a company. */
function WipeForm({ target: { company, mode }, onDone, actions }: { target: WipeTarget; onDone: () => void; actions: AdminActions }) {
  const { t } = useTranslation()
  const [name, setName] = useState('')
  const counts = useQuery({ queryKey: ['admin', 'records', company.id], queryFn: () => adminApi.companyRecords(company.id) })
  const pending = (mode === 'remove' ? actions.deleteCompany : actions.clearCompany).isPending
  const matches = name.trim() === company.name.trim()
  const submit = (e: FormEvent) => {
    e.preventDefault()
    if (!matches) return
    const vars = { id: company.id, confirmName: name }
    approveWrites()
    if (mode === 'remove') actions.deleteCompany.mutate(vars, { onSuccess: onDone })
    else actions.clearCompany.mutate(vars, { onSuccess: onDone })
  }
  return (
    <form onSubmit={submit} noValidate className="space-y-3">
      <div className="space-y-1">
        <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">{t('admin.clear.deletes')}</p>
        {counts.data ? <Counts counts={counts.data} /> : <Skeleton className="h-24 rounded-xl" />}
      </div>
      <Consequences mode={mode} />
      <TextField label={t('admin.clear.typeName')} placeholder={company.name} autoComplete="off" value={name} onChange={setName} />
      <div className="flex justify-end">
        <Button type="submit" variant="destructive" disabled={!matches || pending}>
          {mode === 'remove' ? <Trash2 /> : <Eraser />} {t(`admin.${mode}.action`)}
        </Button>
      </div>
    </form>
  )
}

export function WipeCompanyDialog({ target, onClose, actions }: { target: WipeTarget | null; onClose: () => void; actions: AdminActions }) {
  const { t } = useTranslation()
  return (
    <Dialog open={!!target} onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="max-w-md">
        <DialogHeader><DialogTitle>{target && t(`admin.${target.mode}.title`, { name: target.company.name })}</DialogTitle></DialogHeader>
        {target && <WipeForm key={target.company.id + target.mode} target={target} onDone={onClose} actions={actions} />}
      </DialogContent>
    </Dialog>
  )
}
