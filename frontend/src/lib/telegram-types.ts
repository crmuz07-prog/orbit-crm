/** Telegram bot (Convers leads): rules the CRM applies and the listener's live status. */

export interface TelegramSettings {
  enabled: boolean
  /** Unset: the Instagram card's stage / owner. */
  stage_id: string | null
  owner_id: string | null
  /** Round robin: new deals go to these members in turn (overrides `owner_id`). */
  rotation_user_ids: string[]
  /** Take a lead only if it has any of these tags (empty = all). */
  filter_tags: string[]
  /** Take a lead only if its ad name contains this. */
  filter_ad: string | null
  require_phone: boolean
  /** Take only leads written at or after this moment. */
  since: string | null
  /** The server has the Telegram secrets for this workspace. */
  server_ready: boolean
  /** The listener checked in within the last minute and a half. */
  connected: boolean
  heartbeat_at: string | null
  last_lead_at: string | null
  last_error: string | null
  last_error_at: string | null
  skipped: number
  leads_today: number
  bot_path: string
  bot_token: string
}

export type TelegramPatch = Partial<Pick<TelegramSettings,
  'enabled' | 'stage_id' | 'owner_id' | 'rotation_user_ids' | 'filter_tags' | 'filter_ad' | 'require_phone' | 'since'>>
