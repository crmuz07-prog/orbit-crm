/** Client lead report (Reports → Clients): tables by manager and the lead list. */
import type { CustomValue } from './fields-types'

export interface ReportManager { id: string | null; name: string }

export type RowCode = 'good' | 'bad' | 'unset' | 'none' | 'total' | 'overdue' | 'today' | 'warned'

export interface ManagerRow {
  label: string
  /** Fixed rows are translated on screen. */
  code: RowCode | null
  kind: 'value' | 'none' | 'total' | 'extra'
  total: number
  /** Owner id ("" = no owner) → count. */
  by_owner: Record<string, number>
  share: number | null
  warn: boolean
  color: string | null
}

export interface ManagerTable { key: string; title: string | null; multi: boolean; rows: ManagerRow[] }

export interface ClientLead {
  id: string
  number: number
  name: string
  created_at: string
  stage_id: string | null
  contact_name: string | null
  phone: string | null
  custom: Record<string, CustomValue>
  owner_id: string | null
  lead_status: 'good' | 'bad' | null
  reject_reason: string | null
  note: string | null
  last_contact: string | null
  next_contact: string | null
  overdue: boolean
  reason_missing: boolean
}

export interface ClientReport {
  kpis: { total: number; good: number; bad: number; overdue: number; today: number }
  managers: ReportManager[]
  tables: ManagerTable[]
  leads: ClientLead[]
}
