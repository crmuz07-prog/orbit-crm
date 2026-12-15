import { useTranslation } from 'react-i18next'
import { CheckField } from '@/components/common/check-field'
import { SelectField } from '@/components/common/form-fields'
import { useMembers } from '@/features/team/useMembers'
import { useOpenStageOptions } from '@/hooks/useStageOptions'
import type { TelegramSettings } from '@/lib/types'
import type { TelegramActions } from './useTelegram'

/** Where Telegram leads land and who gets them: a fixed owner, or new deals in turn among the ticked members. */
export function TelegramRouting({ settings, update }: { settings: TelegramSettings; update: TelegramActions['update'] }) {
  const { t } = useTranslation()
  const { members } = useMembers()
  const stageOptions = useOpenStageOptions()
  const rotation = settings.rotation_user_ids
  const toggle = (id: string, on: boolean) => update.mutate({ rotation_user_ids: on ? [...rotation, id] : rotation.filter((u) => u !== id) })
  return (
    <section className="space-y-3 border-t border-foreground/[0.06] pt-3">
      <h3 className="text-sm font-medium">{t('tgBot.routing')}</h3>
      <div className="grid gap-3 sm:grid-cols-2">
        <SelectField label={t('tgBot.stage')} value={settings.stage_id ?? ''} emptyLabel={t('tgBot.likeInstagram')} options={stageOptions}
          onChange={(v) => update.mutate({ stage_id: v || null })} />
        <SelectField label={t('tgBot.owner')} value={rotation.length ? '' : settings.owner_id ?? ''} disabled={rotation.length > 0}
          emptyLabel={rotation.length ? t('tgBot.byRotation') : t('tgBot.likeInstagram')}
          options={members.map((m) => ({ value: m.user_id, label: m.full_name }))} onChange={(v) => update.mutate({ owner_id: v || null })} />
      </div>
      <div className="space-y-2">
        <p className="text-sm">{t('tgBot.rotation')}</p>
        <p className="text-xs text-muted-foreground">{t('tgBot.rotationHint')}</p>
        <div className="flex flex-wrap gap-x-3 gap-y-2">
          {members.map((m) => (
            <CheckField key={m.user_id} label={m.full_name} checked={rotation.includes(m.user_id)} disabled={update.isPending}
              onChange={(on) => toggle(m.user_id, on)} />
          ))}
        </div>
      </div>
    </section>
  )
}
