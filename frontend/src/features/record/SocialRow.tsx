import { useTranslation } from 'react-i18next'
import type { Company } from '@/lib/types'
import type { Patch } from './RecordDraft'
import { InlineField } from './InlineField'

const URL = { telegram: 'https://t.me/', instagram: 'https://www.instagram.com/' } as const
type Field = keyof typeof URL

/** A company's Telegram / Instagram handle: shown as a link, edited as "@name" or a pasted link (the API keeps the name). */
export function SocialRow({ company, field, readOnly, toPatch }: {
  company: Company; field: Field; readOnly: boolean; toPatch: (value: string) => Patch | null
}) {
  const { t } = useTranslation()
  const handle = company[field]
  return (
    <InlineField label={t(`feedFields.${field}`)} name={field} raw={handle ?? ''} editor={{ kind: 'text' }} readOnly={readOnly} toPatch={toPatch}
      display={handle && (
        <a href={`${URL[field]}${encodeURIComponent(handle)}`} target="_blank" rel="noreferrer noopener"
          onClick={(e) => e.stopPropagation()} className="text-primary hover:underline">@{handle}</a>
      )} />
  )
}
