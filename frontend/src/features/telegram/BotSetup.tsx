import { useTranslation } from 'react-i18next'
import { CopyField } from '@/components/common/copy-field'
import { publicApiUrl } from '@/lib/http'
import type { TelegramSettings } from '@/lib/types'

/** For a bot run outside the server (telegram-bot/ README): the endpoint and its Bearer token. Folded: rarely needed. */
export function BotSetup({ settings }: { settings: TelegramSettings }) {
  const { t } = useTranslation()
  return (
    <details className="rounded-xl border border-foreground/[0.06] px-4 py-2">
      <summary className="cursor-pointer select-none text-xs font-medium text-muted-foreground">{t('tgBot.external')}</summary>
      <div className="space-y-2 pt-3">
        <p className="text-xs text-muted-foreground">{t('tgBot.externalHint')}</p>
        <div className="grid gap-3 sm:grid-cols-2">
          <CopyField label={t('tgBot.botUrl')} value={publicApiUrl(settings.bot_path)} />
          <CopyField label={t('tgBot.botToken')} value={settings.bot_token} secret />
        </div>
      </div>
    </details>
  )
}
