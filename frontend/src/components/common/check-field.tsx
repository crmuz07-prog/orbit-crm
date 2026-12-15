import { Checkbox } from '@/components/ui/checkbox'

/** A labelled square checkbox for on/off settings (telephony, Telegram bot). */
export function CheckField({ label, checked, onChange, disabled }: { label: string; checked: boolean; onChange: (v: boolean) => void; disabled?: boolean }) {
  return (
    <label className="flex cursor-pointer items-center gap-2 text-sm has-[:disabled]:cursor-default has-[:disabled]:opacity-60">
      <Checkbox checked={checked} disabled={disabled} onCheckedChange={(v) => onChange(v === true)} className="rounded-md" /> {label}
    </label>
  )
}
