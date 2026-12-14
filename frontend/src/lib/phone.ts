/**
 * Phones are stored as E.164 ("+998901234567", the server's `normalize_phone`) and shown grouped the way people dial
 * them: "+998 90 123 45 67" (Uzbekistan), "+7 912 345 67 89" (Russia / Kazakhstan), "+<digits>" elsewhere.
 */
const UZ = '998'
const UZ_NATIONAL = 9
const MIN_DIGITS = 7
const MAX_DIGITS = 15

const digitsOf = (raw: string) => raw.replace(/\D/g, '')

/** Splits digits into groups of the given sizes; leftovers past the last group stay together. */
function group(digits: string, sizes: number[]): string {
  const parts: string[] = []
  let rest = digits
  for (const size of sizes) {
    if (!rest) break
    parts.push(rest.slice(0, size))
    rest = rest.slice(size)
  }
  if (rest) parts.push(rest)
  return parts.join(' ')
}

/** Formats a phone, complete or still being typed. A local Uzbek number ("90 123…") gets its +998. */
export function formatPhone(raw: string): string {
  const digits = digitsOf(raw).slice(0, MAX_DIGITS)
  const international = raw.trim().startsWith('+')
  if (!digits) return international ? '+' : ''
  if (digits.startsWith(UZ)) return `+${UZ} ${group(digits.slice(3, 3 + UZ_NATIONAL), [2, 3, 2, 2])}`.trimEnd()
  if (!international) return `+${UZ} ${group(digits.slice(0, UZ_NATIONAL), [2, 3, 2, 2])}`
  if (digits.startsWith('7')) return `+7 ${group(digits.slice(1, 11), [3, 3, 2, 2])}`.trimEnd()
  return `+${digits}`
}

/** The stored form, or null when the text cannot be a phone (fewer than 7 / more than 15 digits). */
export function normalizePhone(raw: string): string | null {
  const digits = digitsOf(raw)
  if (digits.length < MIN_DIGITS || digits.length > MAX_DIGITS) return null
  return digits.length === UZ_NATIONAL ? `+${UZ}${digits}` : `+${digits}`
}

/** How a stored phone reads anywhere in the app; legacy values that are not phones are shown as typed. */
export function displayPhone(stored: string | null | undefined): string {
  if (!stored) return ''
  const canonical = normalizePhone(stored)
  return canonical ? formatPhone(canonical) : stored
}

/** What an empty phone input shows: the country code, typed out (people then type only the operator code and number). */
export const PHONE_PREFIX = `+${UZ}`

/** Nothing but the prefix (or nothing at all) — the person did not enter a phone. */
export const isBlankPhone = (text: string) => ['', UZ].includes(digitsOf(text))

export const telHref = (stored: string) => `tel:${normalizePhone(stored) ?? stored}`
