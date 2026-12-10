import { useTranslation } from 'react-i18next'
import { useNavigate } from 'react-router-dom'
import { Search } from 'lucide-react'
import { CompanyLogo, PersonAvatar } from '@/components/common/avatars'
import { DataTable, type Column, type Selection } from '@/components/common/data-table'
import { EmptyState } from '@/components/common/states'
import { Card } from '@/components/ui/card'
import { DealsCell, EmailCell, LastActivityCell, PhoneCell, TaskCell } from '@/features/people/cells'
import type { Rollup } from '@/features/people/useDealRollups'
import { useOwnerColumn } from '@/features/team/OwnerField'
import { useCrm } from '@/hooks/useData'
import { useLastActivity, type NextTask } from '@/hooks/useNextTasks'
import type { Contact } from '@/lib/types'
import { useLabels } from '@/hooks/useLabels'
import { STAGE_COLORS } from '@/lib/constants'
import { cn, fullName, shortDate } from '@/lib/utils'
import { useClientStageOf } from './useClientBoard'

interface Props {
  contacts: Contact[]
  rollup: (id: string) => Rollup
  nextTask: (id: string) => NextTask
  selection: Selection
}

function useContactColumns({ rollup, nextTask }: Pick<Props, 'rollup' | 'nextTask'>): Column<Contact>[] {
  const owner = useOwnerColumn<Contact>()
  const { companyById, stageById } = useCrm()
  const last = useLastActivity('contact_id')
  const stageOf = useClientStageOf()
  const labels = useLabels()
  const stage = (c: Contact) => { const id = stageOf(c); return id ? stageById.get(id) : undefined }
  const { t } = useTranslation()
  const company = (c: Contact) => (c.company_id ? companyById.get(c.company_id) : undefined)
  return [
    {
      key: 'name', header: t('contacts.colName'), sortValue: (c) => fullName(c),
      cell: (c) => (
        <div className="flex items-center gap-2.5">
          <PersonAvatar name={fullName(c)} size="xs" />
          <div className="min-w-0">
            <p className="max-w-[220px] truncate font-medium">{fullName(c)}</p>
            {c.title && <p className="max-w-[220px] truncate text-[11px] text-muted-foreground">{c.title}</p>}
          </div>
        </div>
      ),
    },
    {
      key: 'stage', header: t('contacts.funnel.colStage'), sortValue: (c) => stage(c)?.position ?? 999,
      cell: (c) => { const s = stage(c); return s ? <span className="inline-flex items-center gap-1.5"><span className={cn('size-2 shrink-0 rounded-full', STAGE_COLORS[s.color].dot)} />{labels.stage(s.name)}</span> : '—' },
    },
    { key: 'phone', header: t('contacts.colPhone'), sortValue: (c) => c.phone ?? '', cell: (c) => <PhoneCell phone={c.phone} links={{ contact_id: c.id, ...(c.company_id ? { company_id: c.company_id } : {}) }} /> },
    { key: 'email', header: t('fields.email'), sortValue: (c) => c.email ?? '', cell: (c) => <EmailCell email={c.email} /> },
    {
      key: 'company', header: t('contacts.colCompany'), sortValue: (c) => company(c)?.name ?? '',
      cell: (c) => { const co = company(c); return co ? <span className="inline-flex items-center gap-1.5"><CompanyLogo name={co.name} size="xs" /> {co.name}</span> : '—' },
    },
    { key: 'deals', header: t('contacts.colOpen'), align: 'right', sortValue: (c) => rollup(c.id).openAmount, cell: (c) => <DealsCell count={rollup(c.id).open} amount={rollup(c.id).openAmount} /> },
    { key: 'task', header: t('deals.colTask'), sortValue: (c) => nextTask(c.id).task?.due_at ?? '9999', cell: (c) => <TaskCell next={nextTask(c.id)} /> },
    { key: 'last', header: t('people.colLast'), sortValue: (c) => last.get(c.id) ?? '', cell: (c) => <LastActivityCell at={last.get(c.id)} /> },
    owner,
    { key: 'created', header: t('contacts.colCreated'), sortValue: (c) => c.created_at, cell: (c) => <span className="text-muted-foreground">{shortDate(c.created_at)}</span> },
  ]
}

/**
 * Columns with nothing to say in this list are left out: no e-mail anywhere, or every company merely repeating the
 * person's name (imports that open one company per client) — and the table is only as wide as what is left.
 */
function useVisibleColumns(contacts: Contact[], columns: Column<Contact>[]) {
  const { companyById } = useCrm()
  const hasEmail = contacts.some((c) => c.email)
  const companyAddsSomething = contacts.some((c) => c.company_id && companyById.get(c.company_id)?.name !== fullName(c))
  return columns.filter((col) => (col.key !== 'email' || hasEmail) && (col.key !== 'company' || companyAddsSomething))
}

export function ContactsTable({ contacts, rollup, nextTask, selection }: Props) {
  const navigate = useNavigate()
  const { t } = useTranslation()
  const columns = useVisibleColumns(contacts, useContactColumns({ rollup, nextTask }))
  return (
    <Card>
      <DataTable rows={contacts} columns={columns} selection={selection} minWidth={columns.length * 110}
        onRowClick={(c) => navigate(`/contacts/${c.id}`)} empty={<EmptyState icon={Search} title={t('contacts.noMatch')} />} />
    </Card>
  )
}
