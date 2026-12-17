import { useMemo } from 'react'
import { useCrm } from '@/hooks/useData'
import { dealStatus } from '@/lib/metrics'

/** `phone` / `instagram`: a company's first person with a phone / an Instagram handle (shown on the Clients board). */
export type Rollup = { open: number; openAmount: number; won: number; contacts: number; phone: string | null; instagram: string | null }
const empty: Rollup = { open: 0, openAmount: 0, won: 0, contacts: 0, phone: null, instagram: null }

/** Per contact or company: open deals (count, amount), won amount and — for companies — people (HubSpot association metrics). */
export function useDealRollups(link: 'contact_id' | 'company_id') {
  const { deals, contacts, stageById } = useCrm()
  return useMemo(() => {
    const map = new Map<string, Rollup>()
    const get = (id: string) => map.get(id) ?? map.set(id, { ...empty }).get(id)!
    for (const d of deals) {
      const id = d[link]
      if (!id) continue
      const status = dealStatus(d, stageById)
      if (status === 'open') { get(id).open++; get(id).openAmount += d.amount }
      if (status === 'won') get(id).won += d.amount
    }
    if (link === 'company_id') contacts.forEach((c) => {
      if (!c.company_id) return
      const r = get(c.company_id)
      r.contacts++
      r.phone ??= c.phone || null
      r.instagram ??= c.instagram_username || null
    })
    return (id: string) => map.get(id) ?? empty
  }, [deals, contacts, stageById, link])
}
