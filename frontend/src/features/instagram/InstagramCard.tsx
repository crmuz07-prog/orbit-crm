import { FlaskConical, Instagram } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { SelectField } from '@/components/common/form-fields'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { useMembers } from '@/features/team/useMembers'
import { useCrm } from '@/hooks/useData'
import { useLabels } from '@/hooks/useLabels'
import { stagesOf, usePipelines } from '@/hooks/usePipelines'
import { timeAgo } from '@/lib/utils'
import { InstagramConnect } from './InstagramConnect'
import { BotSetup } from './BotSetup'
import { ManualSetup } from './ManualSetup'
import { useInstagramSettings } from './useInstagram'

/** Settings → Integrations → Instagram (owners and admins): connect, where leads land, and a test lead. */
export function InstagramCard() {
  const { t } = useTranslation()
  const labels = useLabels()
  const actions = useInstagramSettings()
  const { settings, update, simulate } = actions
  const { stages } = useCrm()
  const { pipelines } = usePipelines()
  const { members } = useMembers()
  if (!settings) return <Skeleton className="h-72 rounded-2xl" />

  const connected = !!settings.page_id || (settings.has_app_secret && settings.has_access_token)
  const stageOptions = pipelines.flatMap((p) => stagesOf(stages, p.id).filter((s) => !s.is_won && !s.is_lost)
    .map((s) => ({ value: s.id, label: `${labels.pipeline(p.name)} · ${labels.stage(s.name)}` })))
  return (
    <Card>
      <CardHeader title={<span className="inline-flex items-center gap-2"><Instagram className="size-4 text-pink-500" /> {t('igSettings.title')}</span>}
        description={t('igSettings.description')}
        action={<Badge tone={connected ? 'green' : 'gray'}>{connected ? t('igSettings.connected') : t('igSettings.notConnected')}</Badge>} />
      <CardContent className="space-y-3">
        <InstagramConnect settings={settings} actions={actions} />
        <ManualSetup settings={settings} actions={actions} />
        <div className="grid gap-3 sm:grid-cols-2">
          <SelectField label={t('igSettings.stage')} value={settings.stage_id ?? ''} emptyLabel="—" options={stageOptions} onChange={(v) => update.mutate({ stage_id: v || null })} />
          <SelectField label={t('igSettings.owner')} value={settings.owner_id ?? ''} emptyLabel={t('owner.unassigned')}
            options={members.map((m) => ({ value: m.user_id, label: m.full_name }))} onChange={(v) => update.mutate({ owner_id: v || null })} />
        </div>
        <BotSetup settings={settings} />
        <div className="flex flex-wrap items-center gap-2 border-t border-foreground/[0.06] pt-3">
          <Button variant="outline" size="sm" disabled={simulate.isPending} onClick={() => simulate.mutate('message')}><FlaskConical /> {t('instagram.simulateMessage')}</Button>
          <Button variant="outline" size="sm" disabled={simulate.isPending} onClick={() => simulate.mutate('lead_form')}><FlaskConical /> {t('instagram.simulateLead')}</Button>
          {settings.last_event_at && <span className="ml-auto text-xs text-muted-foreground">{t('igSettings.lastEvent', { time: timeAgo(settings.last_event_at) })}</span>}
        </div>
      </CardContent>
    </Card>
  )
}
