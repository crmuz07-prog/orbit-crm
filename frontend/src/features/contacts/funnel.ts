import { useMemo } from 'react'
import type { Tone } from '@/components/ui/badge'
import { useCrm } from '@/hooks/useData'
import { dealStatus } from '@/lib/metrics'
import type { Contact, LeadStatus } from '@/lib/types'

/** Client funnel (HubSpot lead status + lifecycle): qualified by hand before any deal, then derived from the deals. */
export const CLIENT_STAGES = ['new', 'contacted', 'interested', 'opportunity', 'customer', 'repeat', 'unqualified'] as const
export type ClientStage = (typeof CLIENT_STAGES)[number]

const MANUAL: readonly ClientStage[] = ['new', 'contacted', 'interested', 'unqualified']
export const isManual = (stage: ClientStage): stage is LeadStatus => MANUAL.includes(stage)

export const STAGE_TONE: Record<ClientStage, Tone> = {
  new: 'blue', contacted: 'violet', interested: 'amber', opportunity: 'amber', customer: 'green', repeat: 'green', unqualified: 'gray',
}

export const STAGE_BAR: Record<ClientStage, string> = {
  new: 'bg-blue-500', contacted: 'bg-violet-500', interested: 'bg-amber-500', opportunity: 'bg-orange-500', customer: 'bg-emerald-500', repeat: 'bg-emerald-700', unqualified: 'bg-zinc-400',
}

type Tally = { open: number; openAmount: number; won: number }

/** The stage of each contact: won ≥ 2 → repeat, won = 1 → customer, an open deal → opportunity, else its manual status. */
export function useClientStages() {
  const { deals, stageById } = useCrm()
  return useMemo(() => {
    const tally = new Map<string, Tally>()
    for (const d of deals) {
      if (!d.contact_id) continue
      const row = tally.get(d.contact_id) ?? tally.set(d.contact_id, { open: 0, openAmount: 0, won: 0 }).get(d.contact_id)!
      const status = dealStatus(d, stageById)
      if (status === 'open') { row.open++; row.openAmount += d.amount }
      if (status === 'won') row.won++
    }
    const of = (c: Contact): ClientStage => {
      const row = tally.get(c.id)
      if (row && row.won >= 2) return 'repeat'
      if (row?.won === 1) return 'customer'
      if (row && row.open > 0) return 'opportunity'
      return c.lead_status ?? 'new'
    }
    return { of, openAmount: (c: Contact) => tally.get(c.id)?.openAmount ?? 0 }
  }, [deals, stageById])
}
