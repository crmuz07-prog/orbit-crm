import { useTranslation } from 'react-i18next'
import { useCrm } from '@/hooks/useData'
import { useLabels } from '@/hooks/useLabels'
import { EMPLOYEE_RANGES } from '@/lib/constants'
import type { Company, Contact } from '@/lib/types'
import { displayPhone } from '@/lib/phone'
import { money, shortDate } from '@/lib/utils'
import { useClientStageOf, useClientStageOptions } from '@/features/clients/useClientBoard'
import { InlineField } from './InlineField'
import { SocialRow } from './SocialRow'
import { LeadRows } from './LeadRows'
import { CustomFieldRows } from '@/features/fields/CustomFieldRows'
import { OwnerRow } from './OwnerRow'
import { InfoSection } from './RecordCard'
import { RecordDraftProvider } from './RecordDraft'
import { useSaveField } from './useSaveField'

const list = (values: readonly string[]) => values.map((v) => ({ value: v, label: v }))

export function CompanyInfo({ company }: { company: Company }) {
  const { t } = useTranslation()
  const { save, readOnly } = useSaveField('companies')
  const labels = useLabels()
  const stageOf = useClientStageOf()
  const stageOptions = useClientStageOptions()
  const { stageById } = useCrm()
  const text = (field: 'country' | 'city', label: string) => (
    <InlineField label={label} raw={company[field] ?? ''} editor={{ kind: 'text' }} readOnly={readOnly} toPatch={save(field)} />
  )
  return (
    <RecordDraftProvider table="companies" record={company}>
    <InfoSection title={t('card.main')}>
      <OwnerRow module="companies" ownerId={company.owner_id} readOnly={readOnly} toPatch={save('owner_id')} />
      <InlineField label={t('fields.stage')} raw={stageOf(company) ?? ''} display={stageOptions.find((o) => o.value === stageOf(company))?.label}
        editor={{ kind: 'select', options: stageOptions }} readOnly={readOnly} toPatch={save('stage_id')} />
      <InlineField label={t('feedFields.industry')} raw={company.industry ?? ''} display={labels.industry(company.industry)} editor={{ kind: 'select', options: labels.industryOptions, emptyLabel: '—' }} readOnly={readOnly} toPatch={save('industry')} />
      <InlineField label={t('feedFields.employees')} raw={company.employees ?? ''} editor={{ kind: 'select', options: list(EMPLOYEE_RANGES), emptyLabel: '—' }} readOnly={readOnly} toPatch={save('employees')} />
      <LeadRows company={company} readOnly={readOnly} save={save} inReasonStage={!!stageById.get(stageOf(company) ?? '')?.is_lost} />
      <SocialRow company={company} field="telegram" readOnly={readOnly} toPatch={save('telegram')} />
      <SocialRow company={company} field="instagram" readOnly={readOnly} toPatch={save('instagram')} />
      {text('country', t('feedFields.country'))}
      {text('city', t('feedFields.city'))}
      <InlineField label={t('feedFields.annual_revenue')} raw={company.annual_revenue?.toString() ?? ''} display={company.annual_revenue != null && money(company.annual_revenue, undefined, true)}
        editor={{ kind: 'number' }} readOnly={readOnly} toPatch={save('annual_revenue', 'number')} />
      <InlineField label={t('feedFields.description')} raw={company.description ?? ''} editor={{ kind: 'textarea' }} readOnly={readOnly} toPatch={save('description')} />
      <CustomFieldRows table="companies" record={company} />
      <p className="mt-3 text-xs text-muted-foreground">{t('companies.created')}: {shortDate(company.created_at)}</p>
    </InfoSection>
    </RecordDraftProvider>
  )
}

export function ContactInfo({ contact }: { contact: Contact }) {
  const { t } = useTranslation()
  const { companies, companyById } = useCrm()
  const { save, readOnly } = useSaveField('contacts')
  const row = (field: 'first_name' | 'last_name' | 'title' | 'email' | 'phone', label: string, kind: 'text' | 'email' | 'tel' = 'text') => (
    <InlineField label={label} raw={contact[field] ?? ''} display={kind === 'tel' ? displayPhone(contact[field]) : undefined} editor={{ kind }} readOnly={readOnly} toPatch={save(field)} />
  )
  return (
    <RecordDraftProvider table="contacts" record={contact}>
    <InfoSection title={t('card.main')}>
      <OwnerRow module="contacts" ownerId={contact.owner_id} readOnly={readOnly} toPatch={save('owner_id')} />
      {row('phone', t('feedFields.phone'), 'tel')}
      {row('email', t('feedFields.email'), 'email')}
      <InlineField label={t('feedFields.company_id')} raw={contact.company_id ?? ''} display={contact.company_id && companyById.get(contact.company_id)?.name} readOnly={readOnly}
        editor={{ kind: 'select', options: companies.map((c) => ({ value: c.id, label: c.name })) }} toPatch={save('company_id')} />
      {row('title', t('feedFields.title_job'))}
      {row('first_name', t('feedFields.first_name'))}
      {row('last_name', t('feedFields.last_name'))}
      <p className="mt-3 text-xs text-muted-foreground">{t('contacts.colCreated')}: {shortDate(contact.created_at)}</p>
    </InfoSection>
    </RecordDraftProvider>
  )
}
