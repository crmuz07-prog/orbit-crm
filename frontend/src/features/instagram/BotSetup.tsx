import { Send } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { CopyField } from '@/components/common/copy-field'
import { publicApiUrl } from '@/lib/http'
import type { InstagramSettings } from '@/lib/types'

/** Where the Telegram lead bot (telegram-bot/) posts Convers leads, and the token it authenticates with. */
export function BotSetup({ settings }: { settings: InstagramSettings }) {
  const { t } = useTranslation()
  return (
    <section className="space-y-2 border-t border-foreground/[0.06] pt-3">
      <h3 className="inline-flex items-center gap-2 text-sm font-medium"><Send className="size-4 text-sky-500" /> {t('igSettings.botTitle')}</h3>
      <p className="text-xs text-muted-foreground">{t('igSettings.botHint')}</p>
      <div className="grid gap-3 sm:grid-cols-2">
        <CopyField label={t('igSettings.botUrl')} value={publicApiUrl('/api/instagram/bot-leads')} />
        <CopyField label={t('igSettings.botToken')} value={settings.bot_token} secret />
      </div>
    </section>
  )
}
