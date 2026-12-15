import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { CheckField } from '@/components/common/check-field'
import { DateField, TextField } from '@/components/common/form-fields'
import { Button } from '@/components/ui/button'
import type { TelegramSettings } from '@/lib/types'
import type { TelegramActions } from './useTelegram'

const TZ = 'Asia/Tashkent'
/** "since" is a moment; the field shows its Uzbekistan calendar day (Convers stamps leads in that time). */
const toDay = (iso: string | null) => (iso ? new Date(iso).toLocaleDateString('sv-SE', { timeZone: TZ }) : '')

/** Which Convers leads are taken; saved together (one confirm), applied to every lead from then on. */
export function TelegramFilters({ settings, update }: { settings: TelegramSettings; update: TelegramActions['update'] }) {
  const { t } = useTranslation()
  const [tags, setTags] = useState(settings.filter_tags.join(', '))
  const [ad, setAd] = useState(settings.filter_ad ?? '')
  const [phone, setPhone] = useState(settings.require_phone)
  const [since, setSince] = useState(toDay(settings.since))
  const submit = () => update.mutate({
    filter_tags: tags.split(',').map((x) => x.trim()).filter(Boolean), filter_ad: ad.trim() || null, require_phone: phone,
    since: since ? `${since}T00:00:00` : null,
  })
  return (
    <form onSubmit={(e) => { e.preventDefault(); submit() }} className="space-y-3 border-t border-foreground/[0.06] pt-3">
      <div>
        <h3 className="text-sm font-medium">{t('tgBot.filters')}</h3>
        <p className="text-xs text-muted-foreground">{t('tgBot.filtersHint')}</p>
      </div>
      <div className="grid gap-3 sm:grid-cols-2">
        <TextField label={t('tgBot.tags')} value={tags} onChange={setTags} placeholder="ПАКЕТЫ, ПЛЕНКА" />
        <TextField label={t('tgBot.ad')} value={ad} onChange={setAd} placeholder={t('tgBot.adPlaceholder')} />
        <DateField label={t('tgBot.since')} value={since} onChange={setSince} />
        <div className="flex items-end pb-2"><CheckField label={t('tgBot.requirePhone')} checked={phone} onChange={setPhone} /></div>
      </div>
      <div className="flex justify-end"><Button type="submit" variant="outline" disabled={update.isPending}>{t('common.save')}</Button></div>
    </form>
  )
}
