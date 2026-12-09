import { useEffect, useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { CheckCircle2, Facebook, Instagram, Unplug } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { useSearchParams } from 'react-router-dom'
import { toast } from 'sonner'
import { ConfirmDialog } from '@/components/common/confirm-dialog'
import { Button } from '@/components/ui/button'
import type { InstagramSettings } from '@/lib/types'
import type { InstagramActions } from './useInstagram'

const RESULTS = ['done', 'pick', 'no_pages', 'cancelled', 'failed', 'instagram_in_use', 'invalid_token'] as const
type Result = (typeof RESULTS)[number]
const isResult = (v: string | null): v is Result => RESULTS.includes(v as Result)

/** Facebook sends the browser back with `?connect=<result>`: say what happened once, then drop it from the URL. */
function useConnectResult() {
  const { t } = useTranslation()
  const qc = useQueryClient()
  const [params, setParams] = useSearchParams()
  const result = params.get('connect')
  useEffect(() => {
    if (!isResult(result)) return
    // The page was restored from the offline cache, which still holds the settings from before Facebook.
    void qc.invalidateQueries({ queryKey: ['instagram'] })
    const message = t(`igConnect.result.${result}`)
    if (result === 'done') toast.success(message)
    else if (result === 'pick') toast.info(message)
    else toast.error(message)
    setParams((p) => { p.delete('connect'); return p }, { replace: true })
  }, [qc, result, setParams, t])
}

function Connected({ settings, actions }: { settings: InstagramSettings; actions: InstagramActions }) {
  const { t } = useTranslation()
  const [confirm, setConfirm] = useState(false)
  return (
    <div className="glass-subtle flex flex-wrap items-center gap-3 rounded-xl px-4 py-3">
      <CheckCircle2 className="size-5 shrink-0 text-emerald-500" />
      <div className="min-w-0 flex-1">
        <p className="truncate text-sm font-medium">{settings.ig_username ? `@${settings.ig_username}` : t('igSettings.connected')}</p>
        <p className="truncate text-xs text-muted-foreground">{t('igConnect.viaPage', { page: settings.page_name ?? '' })}</p>
      </div>
      <Button variant="ghost" size="sm" onClick={() => setConfirm(true)}><Unplug /> {t('igConnect.disconnect')}</Button>
      <ConfirmDialog open={confirm} onOpenChange={setConfirm} title={t('igConnect.disconnectConfirm')} description={t('igConnect.disconnectDesc')}
        confirmLabel={t('igConnect.disconnect')} irreversible={false} onConfirm={() => actions.disconnect.mutate()} />
    </div>
  )
}

function PickPage({ settings, actions }: { settings: InstagramSettings; actions: InstagramActions }) {
  const { t } = useTranslation()
  return (
    <div className="space-y-2">
      <div>
        <p className="text-sm font-medium">{t('igConnect.pickTitle')}</p>
        <p className="text-xs text-muted-foreground">{t('igConnect.pickDesc')}</p>
      </div>
      <div className="grid gap-2 sm:grid-cols-2">
        {settings.pending_pages.map((page) => (
          <button key={page.id} type="button" disabled={actions.choose.isPending} onClick={() => actions.choose.mutate(page.id)}
            className="glass-subtle flex min-w-0 items-center gap-3 rounded-xl px-4 py-2 text-left transition-colors hover:bg-foreground/[0.04] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:opacity-60">
            <Instagram className="size-4 shrink-0 text-pink-500" />
            <span className="min-w-0">
              <span className="block truncate text-sm font-medium">@{page.ig_username}</span>
              <span className="block truncate text-xs text-muted-foreground">{page.name}</span>
            </span>
          </button>
        ))}
      </div>
    </div>
  )
}

function ConnectButton({ actions }: { actions: InstagramActions }) {
  const { t } = useTranslation()
  return (
    <div className="space-y-3">
      <div className="glass-subtle rounded-xl px-4 py-3">
        <p className="mb-1 text-xs font-medium">{t('igConnect.needTitle')}</p>
        <ol className="list-decimal space-y-1 pl-5 text-xs text-muted-foreground">
          {(['need1', 'need2', 'need3'] as const).map((k) => <li key={k}>{t(`igConnect.${k}`)}</li>)}
        </ol>
      </div>
      <div className="flex flex-wrap items-center gap-3">
        <Button disabled={actions.connect.isPending} onClick={() => actions.connect.mutate()}>
          <Facebook /> {actions.connect.isPending ? t('igConnect.redirecting') : t('igConnect.button')}
        </Button>
        <span className="text-xs text-muted-foreground">{t('igConnect.buttonHint')}</span>
      </div>
    </div>
  )
}

/** The one-click connection through the platform's Meta app; renders nothing when the server has no such app. */
export function InstagramConnect({ settings, actions }: { settings: InstagramSettings; actions: InstagramActions }) {
  useConnectResult()
  if (settings.page_id) return <Connected settings={settings} actions={actions} />
  if (settings.pending_pages.length) return <PickPage settings={settings} actions={actions} />
  if (settings.oauth_available) return <ConnectButton actions={actions} />
  return null
}
