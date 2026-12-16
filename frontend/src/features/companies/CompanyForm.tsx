import { useTranslation } from 'react-i18next'
import { FormLayout, SelectField, TextareaField, TextField, toOptions } from '@/components/common/form-fields'
import { NumberField } from '@/components/common/masked-input'
import { isNew, OwnerField, useMyId } from '@/features/team/OwnerField'
import { useEntityForm } from '@/hooks/useEntityForm'
import { useLabels } from '@/hooks/useLabels'
import { ClientStageFields } from '@/features/clients/ClientStageFields'
import { useClientBoard } from '@/features/clients/useClientBoard'
import { EMPLOYEE_RANGES } from '@/lib/constants'
import type { Company } from '@/lib/types'
import { numberToInput, parseNumberInput } from '@/lib/number-input'
import { blankToNull } from '@/lib/utils'

type Props = { initial?: Partial<Company>; onDone: (row?: Company) => void }

export function CompanyForm({ initial, onDone }: Props) {
  const { t } = useTranslation()
  const labels = useLabels()
  const myId = useMyId()
  // A new client starts in the first stage of the client pipeline on screen (or the board column it was added from).
  const board = useClientBoard()
  const { form, set, submit, isEdit, busy } = useEntityForm({
    table: 'companies',
    label: t('entity.company'),
    initial,
    onDone,
    defaults: (c) => ({
      owner_id: c?.owner_id ?? (isNew(c) ? myId : ''),
      name: c?.name ?? '',
      industry: c?.industry ?? '',
      employees: c?.employees ?? '',
      // A new client is most likely local; the field stays editable.
      country: c?.country ?? (isNew(c) ? t('fields.defaultCountry') : ''),
      city: c?.city ?? '',
      annual_revenue: numberToInput(c?.annual_revenue),
      stage_id: c?.stage_id ?? (c?.id ? board.stageOf(c) : board.stages[0]?.id) ?? '',
      description: c?.description ?? '',
      telegram: c?.telegram ?? '',
      instagram: c?.instagram ?? '',
    }),
    toPayload: (f) => {
      if (!f.name.trim()) return t('validation.companyName')
      return {
        owner_id: f.owner_id || null,
        name: f.name.trim(),
        industry: blankToNull(f.industry),
        employees: blankToNull(f.employees),
        country: blankToNull(f.country),
        city: blankToNull(f.city),
        annual_revenue: parseNumberInput(f.annual_revenue),
        stage_id: f.stage_id || null,
        description: blankToNull(f.description),
        telegram: blankToNull(f.telegram),
        instagram: blankToNull(f.instagram),
      }
    },
  })

  return (
    <FormLayout onSubmit={submit} onCancel={() => onDone()} submitLabel={isEdit ? t('common.saveChanges') : t('dialog.new.company')} busy={busy}>
      <TextField wide autoFocus label={t('fields.companyName')} value={form.name} onChange={(v) => set('name', v)} placeholder={t('examples.companyName')} />
      <ClientStageFields value={form.stage_id} onChange={(v) => set('stage_id', v)} />
      <SelectField label={t('fields.industry')} emptyLabel="—" value={form.industry} onChange={(v) => set('industry', v)} options={labels.industryOptions} />
      <SelectField label={t('fields.employees')} emptyLabel="—" value={form.employees} onChange={(v) => set('employees', v)} options={toOptions(EMPLOYEE_RANGES)} />
      <TextField label={t('fields.country')} value={form.country} onChange={(v) => set('country', v)} placeholder={t('examples.country')} />
      <TextField label={t('fields.city')} value={form.city} onChange={(v) => set('city', v)} placeholder={t('examples.city')} />
      <TextField label={t('fields.telegram')} value={form.telegram} onChange={(v) => set('telegram', v)} placeholder={t('fields.handleHint')} />
      <TextField label={t('fields.instagram')} value={form.instagram} onChange={(v) => set('instagram', v)} placeholder={t('fields.handleHint')} />
      <NumberField wide label={t('fields.revenue')} value={form.annual_revenue} onChange={(v) => set('annual_revenue', v)} />
      <TextareaField label={t('fields.description')} value={form.description} onChange={(v) => set('description', v)} />
      <OwnerField module="companies" value={form.owner_id} onChange={(v) => set('owner_id', v)} />
    </FormLayout>
  )
}
