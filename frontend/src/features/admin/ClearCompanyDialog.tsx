import { useState, type FormEvent } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Trash2 } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { TextField } from '@/components/common/form-fields'
import { Button } from '@/components/ui/button'
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { Skeleton } from '@/components/ui/skeleton'
import { adminApi } from '@/lib/api'
import type { PlatformCompany, RecordCounts } from '@/lib/types'
import type { AdminActions } from './useAdmin'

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

/** Type-the-name confirmation (GitHub / HubSpot style) before deleting all CRM records of one company. */
function ClearForm({ company, onDone, clear }: { company: PlatformCompany; onDone: () => void; clear: AdminActions['clearCompany'] }) {
  const { t } = useTranslation()
  const [name, setName] = useState('')
  const counts = useQuery({ queryKey: ['admin', 'records', company.id], queryFn: () => adminApi.companyRecords(company.id) })
  const matches = name.trim() === company.name.trim()
  const submit = (e: FormEvent) => {
    e.preventDefault()
    if (matches) clear.mutate({ id: company.id, confirmName: name }, { onSuccess: onDone })
  }
  return (
    <form onSubmit={submit} noValidate className="space-y-3">
      <div className="space-y-1">
        <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">{t('admin.clear.deletes')}</p>
        {counts.data ? <Counts counts={counts.data} /> : <Skeleton className="h-24 rounded-xl" />}
      </div>
      <p className="text-xs text-muted-foreground"><span className="font-medium text-foreground">{t('admin.clear.keeps')}:</span> {t('admin.clear.keepsList')}. {t('common.cannotUndo')}</p>
      <TextField label={t('admin.clear.typeName')} placeholder={company.name} autoComplete="off" value={name} onChange={setName} />
      <div className="flex justify-end">
        <Button type="submit" variant="destructive" disabled={!matches || clear.isPending}><Trash2 /> {t('admin.clear.action')}</Button>
      </div>
    </form>
  )
}

export function ClearCompanyDialog({ company, onClose, clear }: { company: PlatformCompany | null; onClose: () => void; clear: AdminActions['clearCompany'] }) {
  const { t } = useTranslation()
  return (
    <Dialog open={!!company} onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="max-w-md">
        <DialogHeader><DialogTitle>{t('admin.clear.title', { name: company?.name ?? '' })}</DialogTitle></DialogHeader>
        {company && <ClearForm key={company.id} company={company} onDone={onClose} clear={clear} />}
      </DialogContent>
    </Dialog>
  )
}
