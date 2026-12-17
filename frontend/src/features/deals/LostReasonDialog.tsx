import { useState } from 'react'
import { motion } from 'framer-motion'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { Textarea } from '@/components/ui/input'
import { useReasons } from '@/features/fields/useFields'
import { LOST_REASONS } from '@/lib/constants'
import { cn } from '@/lib/utils'

interface Props {
  open: boolean
  onOpenChange: (open: boolean) => void
  /** The reason and the note joined (deals keep one text). */
  onConfirm?: (reason: string) => void
  /** The picked reason and the note separately (client cards store them apart). */
  onConfirmParts?: (reason: string | null, notes: string | null) => void
  /** Which reason list to offer. */
  kind?: 'deals' | 'clients'
  /** Wording for other uses (a client moved to "Mos emas"); defaults to the deal texts. */
  title?: string
  description?: string
  confirmLabel?: string
}

/** Pipedrive asks "why was it lost?" — capturing it keeps win/loss analysis honest. */
export function LostReasonDialog({ open, onOpenChange, onConfirm, onConfirmParts, kind = 'deals', title, description, confirmLabel }: Props) {
  const { t } = useTranslation()
  const [reason, setReason] = useState('')
  const [notes, setNotes] = useState('')
  const custom = useReasons(kind)
  // The workspace's own list (Settings) replaces the built-in reasons, so reports group by the same names.
  const reasons = custom.length ? custom.map((r) => r.name) : LOST_REASONS.map((key) => t(`enums.lostReason.${key}`))

  const confirm = () => {
    onConfirm?.([reason, notes.trim()].filter(Boolean).join(' — ') || t('deals.notSpecified'))
    onConfirmParts?.(reason || null, notes.trim() || null)
    setReason('')
    setNotes('')
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-md">
        <DialogHeader>
          <DialogTitle>{title ?? t('deals.lostTitle')}</DialogTitle>
          <DialogDescription>{description ?? t('deals.lostDesc')}</DialogDescription>
        </DialogHeader>
        <div className="flex flex-wrap gap-1.5">
          {reasons.map((label) => {
            return (
              <motion.button
                key={label}
                type="button"
                whileTap={{ scale: 0.95 }}
                onClick={() => setReason(label)}
                className={cn(
                  'rounded-full border px-3 py-1 text-xs font-medium transition-colors',
                  reason === label ? 'border-rose-300 bg-rose-500/10 text-rose-700 dark:border-rose-500/40 dark:text-rose-300' : 'glass-subtle text-muted-foreground hover:text-foreground',
                )}
              >
                {label}
              </motion.button>
            )
          })}
        </div>
        <Textarea value={notes} onChange={(e) => setNotes(e.target.value)} placeholder={t('deals.lostNotes')} />
        <DialogFooter>
          <Button variant="outline" onClick={() => onOpenChange(false)}>{t('common.cancel')}</Button>
          <Button variant="destructive" onClick={confirm}>{confirmLabel ?? t('deals.lostConfirm')}</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
