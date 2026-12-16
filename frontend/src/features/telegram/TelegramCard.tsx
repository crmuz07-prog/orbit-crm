import { Send } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { CheckField } from '@/components/common/check-field'
import { Card, CardContent, CardHeader } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { BotPurge } from './BotPurge'
import { BotSetup } from './BotSetup'
import { StatusBadge, StatusStats } from './TelegramStatus'
import { TelegramFilters } from './TelegramFilters'
import { TelegramRouting } from './TelegramRouting'
import { useTelegramSettings } from './useTelegram'

/** Settings → Integrations → Telegram bot: on/off and status, where leads land and who gets them, which leads are taken. */
export function TelegramCard() {
  const { t } = useTranslation()
  const { settings, update } = useTelegramSettings()
  if (!settings) return <Skeleton className="h-96 rounded-2xl" />
  return (
    <Card>
      <CardHeader title={<span className="inline-flex items-center gap-2"><Send className="size-4 text-sky-500" /> {t('tgBot.title')}</span>}
        description={t('tgBot.description')}
        action={<div className="flex flex-wrap items-center justify-end gap-3">
          <StatusBadge settings={settings} />
          <CheckField label={t('tgBot.enabled')} checked={settings.enabled} disabled={update.isPending} onChange={(v) => update.mutate({ enabled: v })} />
        </div>} />
      <CardContent className="space-y-3">
        <StatusStats settings={settings} />
        <TelegramRouting settings={settings} update={update} />
        <TelegramFilters key={[settings.filter_tags.join(), settings.filter_ad, settings.require_phone, settings.since].join('|')} settings={settings} update={update} />
        <BotPurge leadStageId={settings.stage_id} />
        <BotSetup settings={settings} />
      </CardContent>
    </Card>
  )
}
