import { useMemo, useState } from 'react'
import { Building2, Plus } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { SelectBox } from '@/components/common/form-fields'
import { Page } from '@/components/common/page'
import { CreateButton, ExportButton } from '@/components/common/record-actions'
import { matches, SearchInput } from '@/components/common/search-input'
import { EmptyState, PageLoading } from '@/components/common/states'
import { Card } from '@/components/ui/card'
import { ClientBoard } from '@/features/clients/ClientBoard'
import { CLIENT_VIEWS, ClientPipelineBar, ClientViewTabs } from '@/features/clients/ClientViewBar'
import { useClientBoard } from '@/features/clients/useClientBoard'
import { CompaniesTable } from '@/features/companies/CompaniesTable'
import { useEntityModal } from '@/features/entity-modal/EntityModalProvider'
import { BulkBar } from '@/features/people/BulkBar'
import { LoosePeopleHint } from '@/features/people/LoosePeopleHint'
import { PeopleTabs } from '@/features/people/PeopleTabs'
import { useDealRollups } from '@/features/people/useDealRollups'
import { usePeopleFilters } from '@/features/people/usePeopleFilters'
import { useCrm } from '@/hooks/useData'
import { usePersistentState } from '@/hooks/usePersistentState'
import { useLabels } from '@/hooks/useLabels'
import type { Company, Contact } from '@/lib/types'
import { fullName } from '@/lib/utils'

export default function CompaniesPage() {
  const { isLoading, companies, contacts } = useCrm()
  const openModal = useEntityModal()
  const { t } = useTranslation()
  const labels = useLabels()
  const [query, setQuery] = useState('')
  const [industry, setIndustry] = useState('')
  const [selected, setSelected] = useState<Set<string>>(new Set())
  // Clients open on the funnel (like Deals); the choice is remembered per browser.
  const [view, setView] = usePersistentState('orbit:clients-view', 'board', CLIENT_VIEWS)
  const board = useClientBoard()
  const rollup = useDealRollups('company_id')
  const filters = usePeopleFilters<Company>('company_id', (c) => rollup(c.id).open, industry ? 1 : 0)

  const people = useMemo(() => {
    const map = new Map<string, Contact[]>()
    for (const c of contacts) if (c.company_id) map.set(c.company_id, [...(map.get(c.company_id) ?? []), c])
    return map
  }, [contacts])
  // The person a search found inside a company ("Doniyor" finds his shop), shown on the row.
  const matchedPerson = (c: Company) => (query.trim() && !matches(query, c.name, c.domain, c.city, c.country)
    ? people.get(c.id)?.find((p) => matches(query, fullName(p), p.phone, p.email)) : undefined)
  const industries = [...new Set(companies.map((c) => c.industry).filter((i): i is string => !!i))].sort()
  // Search and the company filters first; the chips count within that, then narrow it.
  const searched = companies.filter(
    (c) => (!industry || c.industry === industry) && (matches(query, c.name, c.domain, c.city, c.country) || !!matchedPerson(c)),
  )
  const filtered = searched.filter(filters.apply)
  const controls = filters.controls(searched, () => setIndustry(''))
  const newCompany = <CreateButton module="companies" onClick={() => openModal({ kind: 'company' })}><Plus /> {t('companies.newCompany')}</CreateButton>

  if (isLoading) return <PageLoading title={t('companies.title')} />

  return (
    <Page title={t('people.section')} description={t('people.shown', { shown: filtered.length, total: companies.length })} actions={<><ExportButton table="companies" />{newCompany}</>}>
      <div className="mb-2 flex flex-wrap items-center gap-2">
        {view === 'board' && <ClientPipelineBar board={board} />}
        <PeopleTabs />
        <SearchInput value={query} onChange={setQuery} placeholder={t('companies.search')} />
        <SelectBox value={industry} onChange={setIndustry} emptyLabel={t('companies.allIndustries')} options={industries.map((i) => ({ value: i, label: labels.industry(i) }))} className="w-36" />
        {controls.owner}
        {controls.reset}
        <ClientViewTabs view={view} onView={setView} />
      </div>
      <div className="mb-3">{controls.chips}</div>
      <LoosePeopleHint query={query} />
      {view === 'list' && <BulkBar table="companies" selected={selected} onClear={() => setSelected(new Set())} />}
      {companies.length === 0 ? (
        <Card><EmptyState icon={Building2} title={t('companies.empty')} description={t('companies.emptyDesc')} action={newCompany} /></Card>
      ) : view === 'board' ? <ClientBoard companies={filtered} stages={board.stages} stageOf={board.stageOf} /> : <CompaniesTable companies={filtered} matchedPerson={matchedPerson} rollup={rollup} nextTask={filters.nextTask} selection={{ selected, onChange: setSelected }} />}
    </Page>
  )
}
