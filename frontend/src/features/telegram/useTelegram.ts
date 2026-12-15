import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { toast } from 'sonner'
import { telegramApi } from '@/lib/api'
import { notifyError } from '@/lib/notify'
import type { TelegramPatch, TelegramSettings } from '@/lib/types'

const KEY = ['telegram-settings']

/** The bot's rules and status; status refreshes every 30 s while the screen is open (the listener beats that often). */
export function useTelegramSettings() {
  const { t } = useTranslation()
  const qc = useQueryClient()
  return {
    settings: useQuery({ queryKey: KEY, queryFn: telegramApi.settings, refetchInterval: 30_000 }).data,
    update: useMutation({
      mutationFn: (patch: TelegramPatch) => telegramApi.update(patch),
      onSuccess: (data: TelegramSettings) => { qc.setQueryData(KEY, data); toast.success(t('tgBot.saved')) },
      onError: notifyError,
    }),
  }
}

export type TelegramActions = ReturnType<typeof useTelegramSettings>
