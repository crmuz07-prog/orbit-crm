import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Trash2 } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { toast } from 'sonner'
import { ConfirmDialog } from '@/components/common/confirm-dialog'
import { SelectField } from '@/components/common/form-fields'
import { Button } from '@/components/ui/button'
import { useCrm } from '@/hooks/useData'
import { useLabels } from '@/hooks/useLabels'
import { stagesOf, usePipelines } from '@/hooks/usePipelines'
import { useLeadPlacement } from '@/hooks/useStageOptions'
import { telegramApi } from '@/lib/api'
import { notifyError } from '@/lib/notify'

// Deleted cards, contacts and notes disappear from every list and board.
const AFFECTED = [['companies'], ['contacts'], ['activities'], ['events'], ['telegram-settings']]

/** Deletes the client cards the bot imported that nobody has worked on yet (no deals, no manual notes), in one stage. */
export function BotPurge({ leadStageId }: { leadStageId: string | null }) {
  const { t } = useTranslation()
  const labels = useLabels()
  const qc = useQueryClient()
  const { stages } = useCrm()
  const clientPipelines = usePipelines('clients').pipelines
  const lead = useLeadPlacement(leadStageId)
  // Starts on the stage new leads land in (when that is a Clients stage); any Clients stage can be picked.
  const [stageId, setStageId] = useState(lead.kind === 'clients' ? lead.stage?.id ?? '' : '')
  const options = clientPipelines.flatMap((p) => stagesOf(stages, p.id).map((s) => ({ value: s.id, label: `${labels.pipeline(p.name)} · ${labels.stage(s.name)}` })))
  const [confirm, setConfirm] = useState(false)
  const stage = stageId || options[0]?.value || ''
  const count = useQuery({ queryKey: ['telegram-purge', stage], queryFn: () => telegramApi.purgeCount(stage), enabled: !!stage }).data?.count ?? 0
  const purge = useMutation({
    mutationFn: () => telegramApi.purge(stage),
    onSuccess: ({ count: n }) => { toast.success(t('tgBot.purged', { count: n })); return Promise.all([['telegram-purge'], ...AFFECTED].map((queryKey) => qc.invalidateQueries({ queryKey }))) },
    onError: notifyError,
  })
  return (
    <details className="rounded-xl border border-foreground/[0.06] px-4 py-2">
      <summary className="cursor-pointer select-none text-xs font-medium text-muted-foreground">{t('tgBot.purgeTitle')}</summary>
      <div className="space-y-3 pt-3">
        <p className="text-xs text-muted-foreground">{t('tgBot.purgeHint')}</p>
        <div className="flex flex-wrap items-end gap-3">
          <div className="min-w-56 flex-1">
            <SelectField label={t('tgBot.purgeStage')} value={stage} onChange={setStageId}
              options={options} />
          </div>
          <Button variant="destructive" disabled={!count || purge.isPending} onClick={() => setConfirm(true)}>
            <Trash2 /> {t('tgBot.purgeButton', { count })}
          </Button>
        </div>
      </div>
      <ConfirmDialog open={confirm} onOpenChange={setConfirm} title={t('tgBot.purgeConfirm', { count })} description={t('tgBot.purgeDesc')}
        confirmLabel={t('tgBot.purgeButton', { count })} onConfirm={() => purge.mutate()} />
    </details>
  )
}
