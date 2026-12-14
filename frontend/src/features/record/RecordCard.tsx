import { useCallback, useRef, type ReactNode } from 'react'
import { CalendarPlus } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { Composer } from '@/features/activities/Composer'
import { useEntityModal } from '@/features/entity-modal/EntityModalProvider'
import { InstagramReply } from '@/features/instagram/InstagramReply'
import { useAccess } from '@/hooks/useAccess'
import { useCrm } from '@/hooks/useData'
import type { Activity, RecordLink } from '@/lib/types'
import { Feed } from './Feed'
import { cn } from '@/lib/utils'

type Links = { deal_id?: string | null; company_id?: string | null; contact_id?: string | null }

const isPlanned = (a: Activity) => a.type !== 'note' && a.type !== 'call' && !a.done

/** amoCRM's nudge above the composer when nothing is scheduled for this record. */
function TasksHint({ activities, links }: { activities: Activity[]; links: Links }) {
  const { t } = useTranslation()
  const openModal = useEntityModal()
  if (activities.some(isPlanned)) return null
  return (
    <div className="mb-2 inline-flex items-center gap-2 rounded-lg border border-amber-500/30 bg-amber-500/10 px-3 py-1.5 text-xs text-amber-800 dark:text-amber-200">
      <CalendarPlus className="size-3.5" /> {t('feed.noTasks')}{' '}
      <button className="font-medium underline underline-offset-2" onClick={() => openModal({ kind: 'activity', initial: { type: 'task', ...links } })}>{t('feed.addTask')}</button>
    </div>
  )
}

// "The window" below: 100vh minus the 3.5rem top bar and the page gutter above and below it.
/** Centre column: the feed scrolls (newest at the bottom, next to the composer, as in amoCRM). */
function FeedPanel({ link, recordId, activities, links, className }: { link: RecordLink; recordId: string; activities: Activity[]; links: Links; className?: string }) {
  const { can } = useAccess()
  const { contactById } = useCrm()
  // People who wrote on Instagram can be answered from the card (amoCRM / Kommo chat in the lead card).
  const contact = links.contact_id ? contactById.get(links.contact_id) : undefined
  const instagramContact = contact?.instagram_id ? contact.id : undefined
  const scroller = useRef<HTMLDivElement>(null)
  // Called whenever the number of feed items changes (activities and history load separately). The braces matter:
  // scrollTo returns a promise in current browsers, and an effect must not return anything but a cleanup function.
  const toBottom = useCallback(() => {
    scroller.current?.scrollTo({ top: scroller.current.scrollHeight })
  }, [])
  return (
    <section className={cn('glass flex min-h-[320px] flex-col rounded-2xl', className)}>
      {/* Newest at the bottom (amoCRM): a short feed rests on the composer instead of floating at the top. */}
      <div ref={scroller} className="flex min-h-0 flex-1 flex-col overflow-y-auto px-4 py-3"><Feed link={link} recordId={recordId} activities={activities} onItemsChange={toBottom} /></div>
      {can('activities', 'create') && (
        <div className="border-t border-foreground/[0.06] p-3">
          {instagramContact && <InstagramReply contactId={instagramContact} />}
          <TasksHint activities={activities} links={links} />
          <Composer links={links} />
        </div>
      )}
    </section>
  )
}

interface Props {
  /** Left panel: header, properties and linked records of the record. */
  info: ReactNode
  link: RecordLink
  recordId: string
  activities: Activity[]
  links: Links
}

/**
 * The record card shared by deals, companies and contacts: the window split in two — info | feed — at every size from
 * `sm`. Both halves always fill the window and scroll inside themselves as the record grows; the page never scrolls.
 * Linked records, time in stages and lead source live in the info panel, not in cards under it.
 */
export function RecordCard({ info, link, recordId, activities, links }: Props) {
  return (
    <div className="grid grid-cols-1 gap-3 sm:h-[calc(100vh_-_3.5rem_-_2*var(--gutter))] sm:grid-cols-[minmax(240px,2fr)_minmax(0,3fr)] sm:grid-rows-[minmax(0,1fr)] lg:grid-cols-[340px_minmax(0,1fr)] 2xl:grid-cols-[360px_minmax(0,1fr)]">
      <aside className="glass flex min-h-0 flex-col overflow-hidden rounded-2xl">
        <div className="min-h-0 flex-1 overflow-y-auto">{info}</div>
      </aside>
      <FeedPanel link={link} recordId={recordId} activities={activities} links={links} className="sm:min-h-0" />
    </div>
  )
}

/** Header block of the info panel: back link, title, short id, actions; children go under it (stage selector). */
export function InfoHeader({ back, title, shortId, actions, media, children }: { back: ReactNode; title: string; shortId: string; actions?: ReactNode; media?: ReactNode; children?: ReactNode }) {
  return (
    <div className="space-y-3 border-b border-foreground/[0.06] px-4 pb-3 pt-3">
      {/* Back link and actions share the top row so the title (and the picture) get the full width. */}
      <div className="flex items-center justify-between gap-2">
        {back}
        {actions && <div className="flex shrink-0 gap-1">{actions}</div>}
      </div>
      <div className="flex min-w-0 items-center gap-3">
        {media}
        <div className="min-w-0">
          <h1 className="line-clamp-2 break-words text-xl font-semibold tracking-tight" title={title}>{title}</h1>
          <p className="mt-0.5 font-mono text-xs text-muted-foreground">#{shortId}</p>
        </div>
      </div>
      {children}
    </div>
  )
}

/** The small uppercase heading of an info-panel section, with an optional action (e.g. "+") on the right. */
export function SectionHeading({ title, action, className }: { title?: string; action?: ReactNode; className?: string }) {
  if (!title && !action) return null
  return (
    <div className={cn('mb-1 flex min-h-7 items-center justify-between gap-2', className)}>
      {title && <h3 className="truncate text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">{title}</h3>}
      {action}
    </div>
  )
}

export function InfoSection({ title, action, children }: { title?: string; action?: ReactNode; children: ReactNode }) {
  return (
    <section className="px-4 py-2.5">
      <SectionHeading title={title} action={action} />
      {children}
    </section>
  )
}
