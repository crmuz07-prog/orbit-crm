import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { NumberField } from '@/components/common/masked-input'
import { Button } from '@/components/ui/button'
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { useLabels } from '@/hooks/useLabels'
import { numberToInput, parseNumberInput } from '@/lib/number-input'
import type { Deal, Stage } from '@/lib/types'

export interface FinalResult { volume_kg: number | null; price_per_kg: number | null; amount: number }

/**
 * Asked when a deal enters a "final result" stage (e.g. "100% paid, goods in stock"): an order of 100 kg never weighs
 * exactly 100, and the money follows the real weight — reports then count what was actually sold.
 */
export function FinalResultDialog({ deal, stage, onOpenChange, onConfirm }: {
  deal: Deal | null; stage: Stage | null; onOpenChange: (open: boolean) => void; onConfirm: (result: FinalResult) => void
}) {
  const { t } = useTranslation()
  const labels = useLabels()
  const [kg, setKg] = useState('')
  const [price, setPrice] = useState('')
  const [amount, setAmount] = useState('')
  useEffect(() => {
    if (!deal) return
    setKg(numberToInput(deal.volume_kg))
    setPrice(numberToInput(deal.price_per_kg))
    setAmount(numberToInput(deal.amount))
  }, [deal])
  // kg × price, like the deal form; the amount stays editable (a discount, a rounded payment).
  const recompute = (nextKg: string, nextPrice: string) => {
    const k = parseNumberInput(nextKg), p = parseNumberInput(nextPrice)
    if (k !== null && p !== null) setAmount(numberToInput(Math.round(k * p * 100) / 100))
  }
  const confirm = () => onConfirm({ volume_kg: parseNumberInput(kg), price_per_kg: parseNumberInput(price), amount: parseNumberInput(amount) ?? 0 })

  return (
    <Dialog open={!!deal && !!stage} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-md">
        <DialogHeader>
          <DialogTitle>{t('deals.result.title', { stage: stage ? labels.stage(stage.name) : '' })}</DialogTitle>
          <DialogDescription>{t('deals.result.desc', { title: deal?.title ?? '' })}</DialogDescription>
        </DialogHeader>
        <form className="grid gap-3 sm:grid-cols-2" onSubmit={(e) => { e.preventDefault(); confirm() }}>
          <NumberField label={t('deals.result.kg')} value={kg} onChange={(v) => { setKg(v); recompute(v, price) }} />
          <NumberField label={t('fields.pricePerKg')} value={price} onChange={(v) => { setPrice(v); recompute(kg, v) }} />
          <NumberField wide label={t('deals.result.amount')} value={amount} onChange={setAmount} />
          {deal?.volume_kg != null && <p className="text-xs text-muted-foreground sm:col-span-2">{t('deals.result.ordered', { kg: numberToInput(deal.volume_kg) })}</p>}
          <DialogFooter className="sm:col-span-2">
            <Button type="button" variant="outline" onClick={() => onOpenChange(false)}>{t('common.cancel')}</Button>
            <Button type="submit">{t('deals.result.confirm')}</Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
