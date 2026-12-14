import { forwardRef, useId, type InputHTMLAttributes } from 'react'
import { Input } from '@/components/ui/input'
import { formatNumberInput } from '@/lib/number-input'
import { formatPhone, isBlankPhone, PHONE_PREFIX } from '@/lib/phone'
import { cn } from '@/lib/utils'
import { errorProps, Field } from './form-fields'

export type Mask = 'number' | 'phone'

const FORMAT: Record<Mask, (raw: string) => string> = { number: formatNumberInput, phone: formatPhone }
// Characters the caret is anchored to while spaces are added or removed around them.
const SIGNIFICANT = /[\d.,]/

const significantBefore = (text: string, end: number) => [...text.slice(0, end)].filter((ch) => SIGNIFICANT.test(ch)).length

function caretAfter(text: string, count: number): number {
  if (count <= 0) return text.startsWith('+') ? text.search(/\d|$/) : 0
  let seen = 0
  for (let i = 0; i < text.length; i += 1) if (SIGNIFICANT.test(text[i]) && ++seen === count) return i + 1
  return text.length
}

type Props = Omit<InputHTMLAttributes<HTMLInputElement>, 'onChange' | 'value' | 'type'> & { mask: Mask; value: string; onChange: (value: string) => void }

/**
 * A text input that formats as you type (grouped numbers, dialable phones) and keeps the caret where it was. An empty
 * phone shows +998 as real text (not a placeholder); the forms treat a bare prefix as "no phone".
 */
export const MaskedInput = forwardRef<HTMLInputElement, Props>(({ mask, value, onChange, onFocus, ...props }, ref) => (
  <Input ref={ref} type={mask === 'phone' ? 'tel' : 'text'} inputMode={mask === 'phone' ? 'tel' : 'decimal'} autoComplete={mask === 'phone' ? 'tel' : 'off'}
    value={mask === 'phone' && !value ? PHONE_PREFIX : value} {...props}
    onFocus={(e) => {
      const input = e.currentTarget
      if (mask === 'phone' && isBlankPhone(input.value)) requestAnimationFrame(() => input.setSelectionRange(input.value.length, input.value.length))
      onFocus?.(e)
    }}
    onChange={(e) => {
      const input = e.target
      const raw = input.value
      const caret = input.selectionStart ?? raw.length
      const next = FORMAT[mask](raw)
      onChange(next)
      if (caret >= raw.length) return
      // Typed in the middle: put the caret back after the same digit (plus any digits the mask added, like +998).
      const added = significantBefore(next, next.length) - significantBefore(raw, raw.length)
      const at = caretAfter(next, significantBefore(raw, caret) + Math.max(0, added))
      requestAnimationFrame(() => input.setSelectionRange(at, at))
    }} />
))
MaskedInput.displayName = 'MaskedInput'

type FieldProps = { label: string; name?: string; value: string; onChange: (value: string) => void; wide?: boolean; error?: string; placeholder?: string; autoFocus?: boolean; className?: string }

function MaskedField({ mask, label, wide, error, className, ...props }: FieldProps & { mask: Mask }) {
  const id = useId()
  const invalid = errorProps(id, error)
  return (
    <Field label={label} wide={wide} error={error} errorId={`${id}-error`}>
      <MaskedInput mask={mask} {...props} {...invalid} className={cn(mask === 'number' && 'tabular-nums', className, invalid.className)} />
    </Field>
  )
}

export const NumberField = (props: FieldProps) => <MaskedField mask="number" {...props} />
export const PhoneField = (props: FieldProps) => <MaskedField mask="phone" {...props} />
