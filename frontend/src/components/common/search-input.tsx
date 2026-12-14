import { Search } from 'lucide-react'
import { Input } from '@/components/ui/input'
import { cn } from '@/lib/utils'

export function SearchInput({ value, onChange, placeholder, className }: { value: string; onChange: (v: string) => void; placeholder: string; className?: string }) {
  return (
    <div className={cn('relative w-full sm:w-72', className)}>
      <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" />
      <Input value={value} onChange={(e) => onChange(e.target.value)} placeholder={placeholder} className="pl-9" />
    </div>
  )
}

// A query made only of digits and phone punctuation is a phone: "90 123" finds "+998901234567".
const PHONE_QUERY = /^[\d\s+()-]*\d[\d\s+()-]*$/
const digits = (text: string) => text.replace(/\D/g, '')

/** Case-insensitive "contains" across several text fields (phones compared digit by digit) — shared by every list filter. */
export const matches = (query: string, ...fields: (string | null | undefined)[]) => {
  const q = query.trim().toLowerCase()
  if (!q) return true
  const phone = PHONE_QUERY.test(q) ? digits(q) : ''
  return fields.some((f) => !!f && (f.toLowerCase().includes(q) || (phone.length >= 3 && digits(f).includes(phone))))
}
