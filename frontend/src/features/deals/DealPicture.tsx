import { X } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { toast } from 'sonner'
import { IconButton } from '@/components/common/icon-button'
import { ImageTile, useImagePicker } from '@/components/common/image-field'
import { FieldError } from '@/components/common/form-fields'
import { useUpdateRow } from '@/hooks/useData'
import type { Deal } from '@/lib/types'

/** The deal's picture beside its title: add, change or remove it in place (saved at once, like the stage selector). */
export function DealPicture({ deal, readOnly }: { deal: Deal; readOnly: boolean }) {
  const { t } = useTranslation()
  const update = useUpdateRow('deals')
  const save = (image: string | null) =>
    update.mutate({ id: deal.id, patch: { image } }, { onSuccess: () => toast.success(t('common.updated', { entity: t('entity.deal') })) })
  const picker = useImagePicker(save)
  if (readOnly && !deal.image) return null

  return (
    <div className="relative shrink-0">
      <ImageTile src={deal.image} onClick={readOnly ? undefined : picker.open} className="size-16 rounded-xl"
        label={deal.image ? t('fields.changeImage') : t('fields.addImage')} />
      {deal.image && !readOnly && (
        <IconButton label={t('fields.removeImage')} onClick={() => save(null)}
          className="absolute -right-1.5 -top-1.5 size-5 rounded-full bg-background text-muted-foreground shadow ring-1 ring-foreground/10 [&_svg]:size-3"><X /></IconButton>
      )}
      {picker.input}
      {picker.error && <FieldError>{picker.error}</FieldError>}
    </div>
  )
}
