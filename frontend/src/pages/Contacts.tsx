import { useState } from 'react'
import { KanbanSquare, List, Plus, Settings2, Users } from 'lucide-react'
import { Link } from 'react-router-dom'
import { IconButton } from '@/components/common/icon-button'
import { useWorkspaceSession } from '@/auth/AuthProvider'
import { useTranslation } from 'react-i18next'
import { SelectBox } from '@/components/common/form-fields'
import { Page } from '@/components/common/page'
import { CreateButton, ExportButton } from '@/components/common/record-actions'
import { matches, SearchInput } from '@/components/common/search-input'
import { EmptyState, PageLoading } from '@/components/common/states'
import { Card } from '@/components/ui/card'
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Tooltip } from '@/components/ui/tooltip'
import { ClientBoard } from '@/features/contacts/ClientBoard'
import { useClientBoard } from '@/features/contacts/useClientBoard'
import { PipelineSwitcher } from '@/features/deals/PipelineSwitcher'
import { ContactsTable } from '@/features/contacts/ContactsTable'
import { useEntityModal } from '@/features/entity-modal/EntityModalProvider'
import { BulkBar } from '@/features/people/BulkBar'
import { PeopleTabs } from '@/features/people/PeopleTabs'
import { useDealRollups } from '@/features/people/useDealRollups'
import { usePeopleFilters } from '@/features/people/usePeopleFilters'
import { useCrm } from '@/hooks/useData'
import { usePersistentState } from '@/hooks/usePersistentState'
import type { Contact } from '@/lib/types'
import { fullName } from '@/lib/utils'

const VIEWS = ['list', 'board'] as const

export default function ContactsPage() {
  const { isLoading, contacts, companies, companyById } = useCrm()
  const openModal = useEntityModal()
  const { t } = useTranslation()
  const [query, setQuery] = useState(() => new URLSearchParams(window.location.search).get('q') ?? '')
  const [companyId, setCompanyId] = useState('')
  const [view, setView] = usePersistentState('orbit:clients-view', 'board', VIEWS)
  const board = useClientBoard()
  // Pipelines are workspace settings: owners and admins only, like deal pipelines.
  const canSetUp = useWorkspaceSession().role !== 'member'
  const [selected, setSelected] = useState<Set<string>>(new Set())
  const rollup = useDealRollups('contact_id')
  const filters = usePeopleFilters<Contact>('contact_id', (c) => rollup(c.id).open, companyId ? 1 : 0)

  // Search and company first; the chips count within that, then narrow it.
  const searched = contacts.filter((c) => (!companyId || c.company_id === companyId) && matches(query, fullName(c), c.email, c.phone, c.title, c.company_id ? companyById.get(c.company_id)?.name : undefined))
  const filtered = searched.filter(filters.apply)
  const controls = filters.controls(searched, () => setCompanyId(''))
  const newContact = <CreateButton module="contacts" onClick={() => openModal({ kind: 'contact' })}><Plus /> {t('contacts.newContact')}</CreateButton>

  if (isLoading) return <PageLoading title={t('contacts.title')} />

  return (
    <Page title={t('people.section')} description={t('people.shown', { shown: filtered.length, total: contacts.length })} actions={<><ExportButton table="contacts" />{newContact}</>}>
      <div className="mb-2 flex flex-wrap items-center gap-2">
        <PeopleTabs />
        {view === 'board' && <PipelineSwitcher pipelines={board.pipelines} current={board.pipeline} onChange={board.setPipeline} />}
        {view === 'board' && canSetUp && (
          <IconButton label={t('setup.pipe.setUp')} variant="outline" asChild><Link to="/settings?s=pipelines&board=clients"><Settings2 /></Link></IconButton>
        )}
        <SearchInput value={query} onChange={setQuery} placeholder={t('contacts.search')} />
        <SelectBox value={companyId} onChange={setCompanyId} emptyLabel={t('contacts.allCompanies')} options={companies.map((c) => ({ value: c.id, label: c.name }))} className="w-48" />
        {controls.owner}
        {controls.reset}
        <Tabs value={view} onValueChange={(v) => setView(v as (typeof VIEWS)[number])} className="ml-auto">
          <TabsList>
            <Tooltip content={t('contacts.funnel.list')}><TabsTrigger value="list" aria-label={t('contacts.funnel.list')}><List /></TabsTrigger></Tooltip>
            <Tooltip content={t('contacts.funnel.title')}><TabsTrigger value="board" aria-label={t('contacts.funnel.title')}><KanbanSquare /></TabsTrigger></Tooltip>
          </TabsList>
        </Tabs>
      </div>
      <div className="mb-3">{controls.chips}</div>
      {view === 'list' && <BulkBar table="contacts" selected={selected} onClear={() => setSelected(new Set())} />}
      {contacts.length === 0 ? (
        <Card><EmptyState icon={Users} title={t('contacts.empty')} description={t('contacts.emptyDesc')} action={newContact} /></Card>
      ) : view === 'board' ? <ClientBoard contacts={filtered} stages={board.stages} stageOf={board.stageOf} /> : <ContactsTable contacts={filtered} rollup={rollup} nextTask={filters.nextTask} selection={{ selected, onChange: setSelected }} />}
    </Page>
  )
}
