/**
 * Every data change asks first (the owner's rule): the HTTP client waits here before any POST/PATCH/PUT/DELETE.
 * The app-wide confirmation dialog registers itself as the confirmer; without one (tests, sign-in screens) writes pass.
 */

export type WriteKind = 'create' | 'update' | 'delete'

/** The user said no: the request was never sent. Callers treat it as a silent failure (no error toast). */
export class CancelledError extends Error {
  constructor() {
    super('cancelled')
  }
}

export const isCancelled = (error: unknown) => error instanceof CancelledError

// Sign-in flows and background calls are not changes the user makes to data.
const EXEMPT = [/^\/auth\/(login|register|demo|switch|forgot|reset|verify)/, /^\/telephony\/stream-ticket/, /^\/import\/deals\/preview/]

const KIND: Record<string, WriteKind> = { POST: 'create', PUT: 'update', PATCH: 'update', DELETE: 'delete' }

let confirmer: ((kind: WriteKind) => Promise<boolean>) | null = null
let approvedUntil = 0
let pending: Promise<boolean> | null = null

export const setWriteConfirmer = (fn: ((kind: WriteKind) => Promise<boolean>) | null) => {
  confirmer = fn
}

/** The user has just confirmed this step in a dialog of its own: the writes it fires do not ask again. */
export const approveWrites = (ms = 2000) => {
  approvedUntil = Date.now() + ms
}

/** Resolves when the write may be sent; throws `CancelledError` when the user declines. */
export async function guardWrite(method: string, path: string): Promise<void> {
  const kind = KIND[method.toUpperCase()]
  if (!kind || !confirmer || EXEMPT.some((re) => re.test(path)) || Date.now() < approvedUntil) return
  // Several writes fired together (a bulk action) share one question.
  pending ??= confirmer(kind).finally(() => { pending = null })
  const ok = await pending
  if (!ok) throw new CancelledError()
  approveWrites()
}
