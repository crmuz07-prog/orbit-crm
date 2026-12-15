import { AlertTriangle } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { Badge, type Tone } from '@/components/ui/badge'
import type { TelegramSettings } from '@/lib/types'
import { timeAgo } from '@/lib/utils'

type State = 'notReady' | 'off' | 'live' | 'silent'

export function botState(s: TelegramSettings): State {
  if (!s.server_ready) return 'notReady'
  if (!s.enabled) return 'off'
  return s.connected ? 'live' : 'silent'
}

const TONE: Record<State, Tone> = { notReady: 'gray', off: 'gray', live: 'green', silent: 'amber' }

export function StatusBadge({ settings }: { settings: TelegramSettings }) {
  const { t } = useTranslation()
  const state = botState(settings)
  return <Badge tone={TONE[state]}>{t(`tgBot.state.${state}`)}</Badge>
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="min-w-0 rounded-xl border border-foreground/[0.06] px-3 py-2">
      <p className="truncate text-xs text-muted-foreground">{label}</p>
      <p className="truncate text-sm font-medium tabular-nums">{value}</p>
    </div>
  )
}

/** Today's leads, the last one, what the filters skipped and when the server last checked in; plus the last error. */
export function StatusStats({ settings: s }: { settings: TelegramSettings }) {
  const { t } = useTranslation()
  const ago = (iso: string | null) => (iso ? timeAgo(iso) : '—')
  const state = botState(s)
  return (
    <div className="space-y-2">
      {state !== 'live' && <p className="text-xs text-muted-foreground">{t(`tgBot.stateHint.${state}`)}</p>}
      <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
        <Stat label={t('tgBot.today')} value={String(s.leads_today)} />
        <Stat label={t('tgBot.lastLead')} value={ago(s.last_lead_at)} />
        <Stat label={t('tgBot.skipped')} value={String(s.skipped)} />
        <Stat label={t('tgBot.heartbeat')} value={ago(s.heartbeat_at)} />
      </div>
      {s.last_error && s.last_error_at && (
        <p className="flex items-start gap-2 text-xs text-rose-600 dark:text-rose-400">
          <AlertTriangle className="mt-0.5 size-3.5 shrink-0" />
          <span className="min-w-0 break-words">{t('tgBot.lastError', { time: timeAgo(s.last_error_at) })}: {s.last_error}</span>
        </p>
      )}
    </div>
  )
}
