import { useTranslation } from 'react-i18next'
import type { Deal } from '@/lib/types'
import { money } from '@/lib/utils'
import { formatNumberInput } from '@/lib/number-input'
import { InlineField } from './InlineField'
import { useRecordDraft } from './RecordDraft'

type Field = 'volume_kg' | 'price_per_kg'

const label = { volume_kg: 'feedFields.volume_kg', price_per_kg: 'feedFields.price_per_kg' } as const

/**
 * Volume and price per kg on the deal card. Changing one recomputes the amount from the other (its staged value when
 * that one was edited too), so the single save bar writes all three consistently.
 */
export function DealWeightRows({ deal, readOnly }: { deal: Deal; readOnly: boolean }) {
  const { t } = useTranslation()
  const draft = useRecordDraft()
  const current = (field: Field): number | null => {
    const staged = draft.staged(field)
    if (!staged) return deal[field]
    return staged.value === '' ? null : Number(staged.value)
  }
  const toPatch = (field: Field, other: Field) => (value: string) => {
    const mine = value === '' ? null : Number(value)
    if (mine !== null && Number.isNaN(mine)) return null
    const theirs = current(other)
    return mine !== null && theirs !== null ? { [field]: mine, amount: Math.round(mine * theirs * 100) / 100 } : { [field]: mine }
  }

  return (
    <>
      <InlineField name="size" label={t('feedFields.size')} raw={deal.size ?? ''} readOnly={readOnly} editor={{ kind: 'text' }} toPatch={(v) => ({ size: v.trim() || null })} />
      <InlineField name="thickness" label={t('feedFields.thickness')} raw={deal.thickness ?? ''} readOnly={readOnly} editor={{ kind: 'text' }} toPatch={(v) => ({ thickness: v.trim() || null })} />
      <InlineField name="volume_kg" label={t(label.volume_kg)} raw={deal.volume_kg?.toString() ?? ''} readOnly={readOnly} editor={{ kind: 'number' }}
        display={deal.volume_kg != null && t('deals.kg', { value: formatNumberInput(String(deal.volume_kg)) })} toPatch={toPatch('volume_kg', 'price_per_kg')} />
      <InlineField name="price_per_kg" label={t(label.price_per_kg)} raw={deal.price_per_kg?.toString() ?? ''} readOnly={readOnly} editor={{ kind: 'number' }}
        display={deal.price_per_kg != null && money(deal.price_per_kg, deal.currency)} toPatch={toPatch('price_per_kg', 'volume_kg')} />
    </>
  )
}
