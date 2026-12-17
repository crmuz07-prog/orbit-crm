import type {
  AccessOverview, Activity, Attribution, ColumnMap, ImportPreview, ImportResult, LeadReport, AdminUser, AuthConfig, CallDirection, CallLog, CallStats, CompanyPatch, Dashboard, LoginAttempt, MemberPatch, NewLogin,
  Payment, PaymentDraft, Permissions, InstagramPatch, InstagramSettings, InstagramStats, ClientReport, TelegramPatch, TelegramSettings, Pipeline, PipelineKind, PlatformCompany, RecordCounts, DeletedCompany, SimulateKind, RecordEvent, RecordLink, StageMovement, StageTime, ProviderStatus, Role, Session, TableMap, TableName, Team, TeamMember, TelephonySettings, Token, User, WorkspaceChoice,
} from './types'
import { download, http } from './http'

export type Draft<K extends TableName> = Partial<TableMap[K]>

const PATHS: Record<TableName, string> = {
  pipeline_stages: '/stages',
  companies: '/companies',
  contacts: '/contacts',
  deals: '/deals',
  activities: '/activities',
  custom_fields: '/custom-fields',
  lost_reasons: '/lost-reasons',
}

/** Server-managed fields are never sent back to the API. */
function writable<T extends object>(draft: T) {
  const { id: _id, created_at: _c, updated_at: _u, closed_at: _closed, stage_entered_at: _entered, key: _key, entity: _entity, ...rest } = draft as Record<string, unknown>
  return rest
}

export const api = {
  list: <K extends TableName>(t: K) => http<TableMap[K][]>('GET', PATHS[t]),
  create: <K extends TableName>(t: K, draft: Draft<K>) => http<TableMap[K]>('POST', PATHS[t], writable(draft)),
  update: <K extends TableName>(t: K, id: string, patch: Draft<K>) => http<TableMap[K]>('PATCH', `${PATHS[t]}/${id}`, writable(patch)),
  remove: (t: TableName, id: string) => http<void>('DELETE', `${PATHS[t]}/${id}`),
  exportCsv: (t: TableName) => download(`${PATHS[t]}/export`, `${t}.csv`),
  dashboard: () => http<Dashboard>('GET', '/dashboard'),
  seed: () => http<void>('POST', '/workspace/seed'),
  reset: () => http<void>('POST', '/workspace/reset'),
  logCall: (call: CallLog) => http<{ call: Activity; follow_up: Activity | null }>('POST', '/calls', call),
  callStats: () => http<CallStats>('GET', '/calls/stats'),
  reminders: () => http<Activity[]>('GET', '/reminders'),
}

type Simulation = { action: 'start' | 'end'; call_id?: string; phone: string; direction: CallDirection; status?: ProviderStatus; duration?: number }

export const telephonyApi = {
  settings: () => http<TelephonySettings>('GET', '/telephony'),
  update: (patch: Partial<TelephonySettings>) => http<TelephonySettings>('PATCH', '/telephony', patch),
  rotate: () => http<TelephonySettings>('POST', '/telephony/rotate'),
  simulate: (s: Simulation) => http<{ call_id: string; activity: Activity }>('POST', '/telephony/simulate', s),
}

export const authApi = {
  login: (email: string, password: string) => http<Token>('POST', '/auth/login', { email, password }),
  register: (full_name: string, email: string, password: string) => http<Token>('POST', '/auth/register', { full_name, email, password }),
  demo: () => http<Token>('POST', '/auth/demo'),
  me: () => http<Session>('GET', '/auth/me'),
  config: () => http<AuthConfig>('GET', '/auth/config'),
  workspaces: () => http<WorkspaceChoice[]>('GET', '/auth/workspaces'),
  switch: (workspace_id: string) => http<Token>('POST', '/auth/switch', { workspace_id }),
  forgot: (email: string) => http<void>('POST', '/auth/forgot', { email }),
  reset: (token: string, password: string) => http<Token>('POST', '/auth/reset', { token, password }),
  verify: (token: string) => http<User>('POST', '/auth/verify', { token }),
  resendVerification: () => http<void>('POST', '/auth/verify/resend'),
  updateProfile: (full_name: string) => http<User>('PATCH', '/auth/me', { full_name }),
  // Signs other devices out; the response carries this device's new token.
  changePassword: (current_password: string | null, new_password: string) => http<Token>('POST', '/auth/password', { current_password, new_password }),
}

export const teamApi = {
  get: () => http<Team>('GET', '/team'),
  add: (login: NewLogin & { role: Role }) => http<TeamMember & { account_created: boolean }>('POST', '/team/members', login),
  update: (userId: string, patch: MemberPatch) => http<TeamMember>('PATCH', `/team/members/${userId}`, patch),
  remove: (userId: string) => http<void>('DELETE', `/team/members/${userId}`),
  setPassword: (userId: string, password: string) => http<void>('POST', `/team/members/${userId}/password`, { password }),
}

export const pipelinesApi = {
  list: (kind: PipelineKind = 'deals') => http<Pipeline[]>('GET', `/pipelines?kind=${kind}`),
  create: (name: string, kind: PipelineKind = 'deals') => http<Pipeline>('POST', '/pipelines', { name, kind }),
  update: (id: string, patch: Partial<Pick<Pipeline, 'name' | 'position' | 'is_default'>>) => http<Pipeline>('PATCH', `/pipelines/${id}`, patch),
  remove: (id: string) => http<void>('DELETE', `/pipelines/${id}`),
  /** Deletes a stage; its deals first move to `moveTo` (a stage of the same pipeline). */
  removeStage: (id: string, moveTo?: string) => http<void>('DELETE', `/pipelines/stages/${id}${moveTo ? `?move_to=${encodeURIComponent(moveTo)}` : ''}`),
}

export const historyApi = {
  events: (link: RecordLink, id: string) => http<RecordEvent[]>('GET', `/events?${link}=${encodeURIComponent(id)}`),
  stageTimes: (dealId: string) => http<StageTime[]>('GET', `/deals/${dealId}/stage-times`),
  movement: (pipelineId: string, days: number) => http<StageMovement[]>('GET', `/reports/deal-movement?pipeline_id=${encodeURIComponent(pipelineId)}&days=${days}`),
}

export const instagramApi = {
  settings: () => http<InstagramSettings>('GET', '/instagram'),
  update: (patch: InstagramPatch) => http<InstagramSettings>('PATCH', '/instagram', patch),
  rotate: () => http<InstagramSettings>('POST', '/instagram/rotate'),
  connectStart: () => http<{ url: string }>('GET', '/instagram/connect/start'),
  choosePage: (page_id: string) => http<InstagramSettings>('POST', '/instagram/connect/choose', { page_id }),
  disconnect: () => http<InstagramSettings>('DELETE', '/instagram/connect'),
  simulate: (kind: SimulateKind, extra: { name?: string; text?: string; phone?: string; ad_id?: string } = {}) => http<{ received: number }>('POST', '/instagram/simulate', { kind, ...extra }),
  reply: (contact_id: string, text: string) => http<Activity>('POST', '/instagram/reply', { contact_id, text }),
  stats: (days: number) => http<InstagramStats>('GET', `/instagram/stats?days=${days}`),
}

export const telegramApi = {
  settings: () => http<TelegramSettings>('GET', '/telegram/settings'),
  update: (patch: TelegramPatch) => http<TelegramSettings>('PATCH', '/telegram/settings', patch),
  purgeCount: (stage_id: string) => http<{ count: number }>('GET', `/telegram/purge?stage_id=${encodeURIComponent(stage_id)}`),
  purge: (stage_id: string) => http<{ count: number }>('POST', '/telegram/purge', { stage_id }),
}

export const importApi = {
  preview: (filename: string, content: string) => http<ImportPreview>('POST', '/import/deals/preview', { filename, content }),
  run: (filename: string, content: string, pipeline_id: string, columns: ColumnMap[], company_per_contact: boolean) =>
    http<ImportResult>('POST', '/import/deals', { filename, content, pipeline_id, columns, company_per_contact }),
}

export const reportsApi = {
  attribution: (dealId: string) => http<Attribution | null>('GET', `/reports/attribution/${dealId}`),
  leads: (pipelineId: string, from: string, to: string) =>
    http<LeadReport>('GET', `/reports/leads?pipeline_id=${encodeURIComponent(pipelineId)}&date_from=${from}&date_to=${to}`),
  clients: (pipelineId: string, from: string, to: string) =>
    http<ClientReport>('GET', `/reports/clients?pipeline_id=${encodeURIComponent(pipelineId)}&date_from=${from}&date_to=${to}`),
}

export const accessApi = {
  get: () => http<AccessOverview>('GET', '/access'),
  createRole: (name: string, permissions: Permissions) => http<void>('POST', '/access/roles', { name, permissions }),
  updateRole: (id: string, patch: { name?: string; permissions?: Permissions; is_default?: boolean }) => http<void>('PATCH', `/access/roles/${id}`, patch),
  deleteRole: (id: string) => http<void>('DELETE', `/access/roles/${id}`),
  createTeam: (name: string) => http<void>('POST', '/access/teams', { name }),
  renameTeam: (id: string, name: string) => http<void>('PATCH', `/access/teams/${id}`, { name }),
  deleteTeam: (id: string) => http<void>('DELETE', `/access/teams/${id}`),
}

export const adminApi = {
  loginAttempts: () => http<LoginAttempt[]>('GET', '/admin/login-attempts'),
  companies: () => http<PlatformCompany[]>('GET', '/admin/companies'),
  createCompany: (name: string, owner: NewLogin) => http<PlatformCompany>('POST', '/admin/companies', { name, owner }),
  updateCompany: (id: string, patch: CompanyPatch) => http<PlatformCompany>('PATCH', `/admin/companies/${id}`, patch),
  companyRecords: (id: string) => http<RecordCounts>('GET', `/admin/companies/${id}/records`),
  clearCompany: (id: string, confirm_name: string) => http<RecordCounts>('POST', `/admin/companies/${id}/clear`, { confirm_name }),
  deleteCompany: (id: string, confirm_name: string) => http<DeletedCompany>('POST', `/admin/companies/${id}/delete`, { confirm_name }),
  companyPayments: (id: string) => http<Payment[]>('GET', `/admin/companies/${id}/payments`),
  recordPayment: (id: string, draft: PaymentDraft) => http<Payment>('POST', `/admin/companies/${id}/payments`, draft),
  payments: () => http<Payment[]>('GET', '/admin/payments'),
  users: () => http<AdminUser[]>('GET', '/admin/users'),
  createUser: (login: NewLogin & { workspace_id: string | null; role: Role }) => http<AdminUser>('POST', '/admin/users', login),
  updateUser: (id: string, patch: Partial<Pick<AdminUser, 'full_name' | 'is_active' | 'is_superadmin'>>) => http<AdminUser>('PATCH', `/admin/users/${id}`, patch),
  setPassword: (id: string, password: string) => http<void>('POST', `/admin/users/${id}/password`, { password }),
  addMembership: (id: string, workspace_id: string, role: Role) => http<AdminUser>('POST', `/admin/users/${id}/memberships`, { workspace_id, role }),
  removeMembership: (id: string, workspaceId: string) => http<AdminUser>('DELETE', `/admin/users/${id}/memberships/${workspaceId}`),
}
