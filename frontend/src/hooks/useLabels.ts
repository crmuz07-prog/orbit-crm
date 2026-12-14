import { useTranslation } from 'react-i18next'
import { DEAL_SOURCES, INDUSTRIES } from '@/lib/constants'

/**
 * Built-in role names, sources and industries are stored in English and shown in the user's language. Pipeline and
 * stage names are the team's own data (seeded in Uzbek, renamed freely): they are shown exactly as written, so a board
 * reads the same for everyone, whatever language each person uses.
 */
const ROLE = { 'Sales rep': 'salesRep', 'Team lead': 'teamLead', Viewer: 'viewer' } as const
const SOURCE = { Inbound: 'inbound', Outbound: 'outbound', Referral: 'referral', Partner: 'partner', Event: 'event', Website: 'website' } as const
const INDUSTRY = {
  SaaS: 'saas', Fintech: 'fintech', Logistics: 'logistics', Manufacturing: 'manufacturing', Healthcare: 'healthcare', Energy: 'energy',
  Retail: 'retail', Telecom: 'telecom', Education: 'education', Aerospace: 'aerospace', 'Food & Beverage': 'food', Mining: 'mining',
  Cybersecurity: 'cybersecurity', Other: 'other',
} as const

const keyOf = <M extends Record<string, string>>(map: M, value: string | null | undefined) => (value && value in map ? map[value as keyof M] : undefined)

export function useLabels() {
  const { t } = useTranslation()
  const stage = (name: string) => name
  const pipeline = (name: string) => name
  const role = (name: string) => { const k = keyOf(ROLE, name); return k ? t(`defaults.role.${k}`) : name }
  const source = (value: string | null | undefined) => { const k = keyOf(SOURCE, value); return k ? t(`options.source.${k}`) : value ?? '' }
  const industry = (value: string | null | undefined) => { const k = keyOf(INDUSTRY, value); return k ? t(`options.industry.${k}`) : value ?? '' }
  return {
    stage, pipeline, role, source, industry,
    sourceOptions: DEAL_SOURCES.map((v) => ({ value: v, label: source(v) })),
    industryOptions: INDUSTRIES.map((v) => ({ value: v, label: industry(v) })),
  }
}
