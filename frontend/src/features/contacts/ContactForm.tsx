import { useTranslation } from 'react-i18next'
import { FormLayout, SelectField, TextField } from '@/components/common/form-fields'
import { PhoneField } from '@/components/common/masked-input'
import { useCrm } from '@/hooks/useData'
import { isNew, OwnerField, useMyId } from '@/features/team/OwnerField'
import { useEntityForm } from '@/hooks/useEntityForm'
import type { Contact } from '@/lib/types'
import { formatPhone, isBlankPhone, normalizePhone } from '@/lib/phone'
import { blankToNull } from '@/lib/utils'

type Props = { initial?: Partial<Contact>; onDone: (row?: Contact) => void }

const EMAIL = /^\S+@\S+\.\S+$/

export function ContactForm({ initial, onDone }: Props) {
  const { companies } = useCrm()
  const { t } = useTranslation()
  const myId = useMyId()
  const { form, set, submit, isEdit, busy } = useEntityForm({
    table: 'contacts',
    label: t('entity.contact'),
    initial,
    onDone,
    defaults: (c) => ({
      owner_id: c?.owner_id ?? (isNew(c) ? myId : ''),
      first_name: c?.first_name ?? '',
      last_name: c?.last_name ?? '',
      email: c?.email ?? '',
      phone: c?.phone ? formatPhone(normalizePhone(c.phone) ?? c.phone) : '',
      title: c?.title ?? '',
      company_id: c?.company_id ?? '',
    }),
    toPayload: (f) => {
      if (!f.first_name.trim()) return t('validation.firstName')
      // People live inside a company: the company, not the person, moves through the client funnel.
      if (!f.company_id) return t('validation.company')
      if (f.email && !EMAIL.test(f.email)) return t('validation.email')
      const phone = isBlankPhone(f.phone) ? null : normalizePhone(f.phone)
      if (!isBlankPhone(f.phone) && !phone) return t('validation.phone')
      return {
        owner_id: f.owner_id || null,
        first_name: f.first_name.trim(),
        last_name: f.last_name.trim(),
        email: blankToNull(f.email),
        phone,
        title: blankToNull(f.title),
        company_id: f.company_id,
      }
    },
  })

  return (
    <FormLayout onSubmit={submit} onCancel={() => onDone()} submitLabel={isEdit ? t('common.saveChanges') : t('dialog.new.contact')} busy={busy}>
      <TextField autoFocus label={t('fields.firstName')} value={form.first_name} onChange={(v) => set('first_name', v)} />
      <TextField label={t('fields.lastName')} value={form.last_name} onChange={(v) => set('last_name', v)} />
      <TextField label={t('fields.email')} type="email" value={form.email} onChange={(v) => set('email', v)} placeholder={t('examples.email')} />
      <PhoneField label={t('fields.phone')} value={form.phone} onChange={(v) => set('phone', v)} />
      <TextField label={t('fields.jobTitle')} value={form.title} onChange={(v) => set('title', v)} placeholder={t('examples.jobTitle')} />
      <SelectField label={t('fields.companyRequired')} placeholder={t('fields.chooseCompany')} value={form.company_id} onChange={(v) => set('company_id', v)} options={companies.map((c) => ({ value: c.id, label: c.name }))} />
      <OwnerField module="contacts" value={form.owner_id} onChange={(v) => set('owner_id', v)} />
    </FormLayout>
  )
}
