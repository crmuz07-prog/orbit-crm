import { toast } from 'sonner'
import { errorMessage } from './utils'
import { isCancelled } from './write-guard'

/** Reports a failed request; a change the user declined in the confirmation dialog is not an error. */
export const notifyError = (error: unknown) => {
  if (!isCancelled(error)) toast.error(errorMessage(error))
}
