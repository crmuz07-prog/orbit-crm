import { useState } from 'react'
import { RefreshCw } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { ConfirmDialog } from '@/components/common/confirm-dialog'
import { CopyField } from '@/components/common/copy-field'
import { TextField } from '@/components/common/form-fields'
import { Button } from '@/components/ui/button'
import { publicApiUrl } from '@/lib/http'
import type { InstagramSettings } from '@/lib/types'
import type { InstagramActions } from './useInstagram'

/** Write-only secrets: the saved value is never shown; typing replaces it. */
function SecretsForm({ settings, save }: { settings: InstagramSettings; save: InstagramActions['update'] }) {
  const { t } = useTranslation()
  const [appSecret, setAppSecret] = useState('')
  const [token, setToken] = useState('')
  const [account, setAccount] = useState(settings.ig_account_id ?? '')
  const submit = () => save.mutate({ ...(appSecret && { app_secret: appSecret }), ...(token && { access_token: token }), ig_account_id: account }, {
    onSuccess: () => { setAppSecret(''); setToken('') },
  })
  return (
    <form onSubmit={(e) => { e.preventDefault(); submit() }} className="grid gap-3 sm:grid-cols-2">
      <TextField label={t('igSettings.appSecret')} type="password" autoComplete="off" value={appSecret} onChange={setAppSecret} placeholder={settings.has_app_secret ? t('igSettings.secretSet') : ''} />
      <TextField label={t('igSettings.accessToken')} type="password" autoComplete="off" value={token} onChange={setToken} placeholder={settings.has_access_token ? t('igSettings.secretSet') : ''} />
      <TextField label={t('igSettings.accountId')} value={account} onChange={setAccount} placeholder="17841400000000000" />
      <div className="flex items-end justify-end"><Button type="submit" variant="outline" disabled={save.isPending}>{t('common.save')}</Button></div>
    </form>
  )
}

function ManualFields({ settings, actions }: { settings: InstagramSettings; actions: InstagramActions }) {
  const { t } = useTranslation()
  const [confirm, setConfirm] = useState(false)
  return (
    <div className="space-y-3">
      <ol className="list-decimal space-y-1 pl-5 text-xs text-muted-foreground">
        {(['step1', 'step2', 'step3', 'step4'] as const).map((k) => <li key={k}>{t(`igSettings.${k}`)}</li>)}
      </ol>
      <div className="grid gap-3 sm:grid-cols-2">
        <CopyField label={t('igSettings.callbackUrl')} value={publicApiUrl(settings.webhook_path)} />
        <CopyField label={t('igSettings.verifyToken')} value={settings.verify_token} secret />
      </div>
      <SecretsForm key={String(settings.has_app_secret) + String(settings.has_access_token)} settings={settings} save={actions.update} />
      <Button variant="ghost" size="sm" onClick={() => setConfirm(true)}><RefreshCw /> {t('igSettings.rotate')}</Button>
      <ConfirmDialog open={confirm} onOpenChange={setConfirm} title={t('igSettings.rotateConfirm')} description={t('igSettings.rotateDesc')}
        confirmLabel={t('igSettings.rotate')} onConfirm={() => actions.rotate.mutate()} />
    </div>
  )
}

/**
 * Connecting with the company's own Meta app (paste the secrets). With the platform app available it is an advanced,
 * folded option, and hidden once connected with Facebook (the two would fight over the same account).
 */
export function ManualSetup({ settings, actions }: { settings: InstagramSettings; actions: InstagramActions }) {
  const { t } = useTranslation()
  if (settings.page_id) return null
  if (!settings.oauth_available) return <ManualFields settings={settings} actions={actions} />
  return (
    <details className="group rounded-xl border border-foreground/[0.06] px-4 py-2">
      <summary className="cursor-pointer select-none text-xs font-medium text-muted-foreground">{t('igConnect.advanced')}</summary>
      <div className="pt-3"><ManualFields settings={settings} actions={actions} /></div>
    </details>
  )
}
