import { useId, useRef, useState } from 'react'
import { ImagePlus, X } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Field } from './form-fields'
import { IconButton } from './icon-button'
import { cn } from '@/lib/utils'

const MAX_SIDE = 256

/**
 * Downsizes a picked picture to a small JPEG data URL. Records keep it inline (no file storage to run or lose on a
 * redeploy), so it must stay a few kilobytes: the server refuses anything over 200 KB.
 */
async function downsize(file: File): Promise<string> {
  const url = URL.createObjectURL(file)
  try {
    const img = new Image()
    img.src = url
    await img.decode()
    const scale = Math.min(1, MAX_SIDE / Math.max(img.naturalWidth, img.naturalHeight))
    const canvas = document.createElement('canvas')
    canvas.width = Math.max(1, Math.round(img.naturalWidth * scale))
    canvas.height = Math.max(1, Math.round(img.naturalHeight * scale))
    const ctx = canvas.getContext('2d')
    if (!ctx) throw new Error('no canvas')
    // JPEG has no transparency: a white backdrop keeps transparent logos readable.
    ctx.fillStyle = '#fff'
    ctx.fillRect(0, 0, canvas.width, canvas.height)
    ctx.drawImage(img, 0, 0, canvas.width, canvas.height)
    return canvas.toDataURL('image/jpeg', 0.82)
  } finally {
    URL.revokeObjectURL(url)
  }
}

/** Opens the file picker and hands back the downsized picture; render `input` once somewhere in the component. */
export function useImagePicker(onPick: (dataUrl: string) => void) {
  const { t } = useTranslation()
  const ref = useRef<HTMLInputElement>(null)
  const [error, setError] = useState<string>()
  const pick = async (file: File | undefined) => {
    if (!file) return
    setError(undefined)
    try { onPick(await downsize(file)) } catch { setError(t('validation.image')) }
  }
  const input = (
    <input ref={ref} type="file" accept="image/png,image/jpeg,image/webp" hidden
      onChange={(e) => { void pick(e.target.files?.[0]); e.target.value = '' }} />
  )
  return { open: () => ref.current?.click(), input, error }
}

/** Picture picker with a preview; `""` = no picture. */
export function ImageField({ label, value, onChange, wide }: { label: string; value: string; onChange: (v: string) => void; wide?: boolean }) {
  const { t } = useTranslation()
  const errorId = useId()
  const picker = useImagePicker(onChange)

  return (
    <Field label={label} wide={wide} error={picker.error} errorId={errorId}>
      <div className="flex items-center gap-3">
        <ImageTile src={value} onClick={picker.open} label={value ? t('fields.changeImage') : t('fields.addImage')} />
        <Button type="button" variant="outline" size="sm" onClick={picker.open}>
          {value ? t('fields.changeImage') : t('fields.addImage')}
        </Button>
        {value && <IconButton label={t('fields.removeImage')} onClick={() => onChange('')} className="size-8 text-muted-foreground"><X /></IconButton>}
        {picker.input}
      </div>
    </Field>
  )
}

/** The square picture (or an "add" placeholder) that opens the picker. */
export function ImageTile({ src, onClick, label, className }: { src?: string | null; onClick?: () => void; label: string; className?: string }) {
  return (
    <button type="button" onClick={onClick} disabled={!onClick} aria-label={label} title={label}
      className={cn('flex size-14 shrink-0 items-center justify-center overflow-hidden rounded-lg border border-dashed border-foreground/15 text-muted-foreground transition enabled:hover:border-primary/40 enabled:hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring',
        src && 'border-solid', className)}>
      {src ? <img src={src} alt="" className="size-full object-cover" /> : <ImagePlus className="size-5" />}
    </button>
  )
}
