/** Money and counts typed with grouped thousands ("5 250 000", "1 200,5") and read back as numbers. */
const MAX_DECIMALS = 2

export function formatNumberInput(raw: string): string {
  const cleaned = raw.replace(/[^\d.,]/g, '')
  const sep = cleaned.search(/[.,]/)
  const whole = (sep < 0 ? cleaned : cleaned.slice(0, sep)).replace(/\D/g, '').replace(/^0+(?=\d)/, '')
  const grouped = whole.replace(/\B(?=(\d{3})+(?!\d))/g, ' ')
  if (sep < 0) return grouped
  const fraction = cleaned.slice(sep + 1).replace(/\D/g, '').slice(0, MAX_DECIMALS)
  return `${grouped || '0'}${cleaned[sep]}${fraction}`
}

/** "5 250 000" → 5250000, "1 200,5" → 1200.5; null for empty text. */
export function parseNumberInput(text: string): number | null {
  const plain = text.replace(/\s/g, '').replace(',', '.')
  if (!plain) return null
  const value = Number(plain)
  return Number.isFinite(value) ? value : null
}

/** A stored number as the input shows it: 5250000 → "5 250 000". */
export const numberToInput = (value: number | null | undefined) => (value == null || value === 0 ? '' : formatNumberInput(String(value)))
