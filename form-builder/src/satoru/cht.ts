/**
 * Satoru: connection to the CHT server this builder is served from.
 *
 * The builder lives at <cht>/exports/builder/, next to the forms panel at
 * <cht>/exports/forms/. Both sit behind the same CHT-admin login (the
 * AuthSession cookie), so every call here is same-origin with credentials.
 *
 * Reading is a small JSON API (forms list, one form's XML and media).
 * Publishing does NOT write to CHT directly: it hands the XLSForm to the
 * forms panel's existing /check step, whose review screen runs every safety
 * check (conversion, validation, scoring tests, history) before anything can
 * be published.
 */

export interface ChtForm {
  id: string
  title: string
  archived: boolean
  reports: number
  media: string[]
}

export class ChtError extends Error {
  constructor (message: string, readonly kind: 'login' | 'forbidden' | 'server' | 'network') {
    super(message)
  }
}

/** True when this build is meant to run inside the CHT stack. */
export const chtEnabled = (): boolean => import.meta.env.VITE_SATORU_CHT !== '0'

/** <cht>/exports/forms/ resolved from the builder's own URL. */
export const formsBase = (): URL => new URL('../forms/', new URL('.', window.location.href))

const LOGIN_PATH = '/medic/login'

const send = async (path: string, init?: RequestInit): Promise<Response> => {
  let res: Response
  try {
    res = await fetch(new URL(path, formsBase()), { credentials: 'same-origin', ...init })
  } catch {
    throw new ChtError('Could not reach the CHT server. Check your connection and try again.', 'network')
  }
  if (res.redirected && new URL(res.url).pathname.startsWith(LOGIN_PATH)) {
    throw new ChtError('Your CHT login has expired. Log in again, then retry.', 'login')
  }
  if (res.status === 403) {
    throw new ChtError('Only CHT administrators can use the form builder.', 'forbidden')
  }
  return res
}

const errorText = async (res: Response): Promise<string> => {
  try {
    const body = await res.clone().json() as { error?: unknown }
    if (typeof body.error === 'string') return body.error
  } catch { /* not JSON */ }
  return `The CHT server answered ${res.status}.`
}

const json = async <T>(path: string): Promise<T> => {
  const res = await send(path)
  if (!res.ok) throw new ChtError(await errorText(res), 'server')
  return await res.json() as T
}

export const getSession = (): Promise<{ user: string, csrf: string }> =>
  json('api/session')

export const listForms = async (): Promise<ChtForm[]> =>
  (await json<{ forms: ChtForm[] }>('api/forms')).forms

export const getFormXml = async (id: string): Promise<string> => {
  const res = await send(`api/form?id=${encodeURIComponent(id)}`)
  if (!res.ok) throw new ChtError(await errorText(res), 'server')
  return await res.text()
}

export const getFormMedia = async (id: string, name: string): Promise<Blob> => {
  const res = await send(`api/form-media?id=${encodeURIComponent(id)}&name=${encodeURIComponent(name)}`)
  if (!res.ok) throw new ChtError(await errorText(res), 'server')
  return await res.blob()
}

export interface PublishRequest {
  formId: string
  xlsx: Uint8Array
  /** Replace the live form with this id; omit for a new form. */
  replace: boolean
  /** New forms only. */
  title?: string
  /** New forms only: whether the form is filled for a person or a place. */
  context?: 'person' | 'place'
  /** Images/audio the form uses (uploaded with it, like the forms panel's media field). */
  media?: Array<{ filename: string, blob: Blob }>
}

/**
 * Send the form to the forms panel's checks. Resolves with the URL of the
 * review page (where the admin sees every check and presses Publish).
 */
export const submitForChecks = async (req: PublishRequest): Promise<string> => {
  const { csrf } = await getSession()
  const body = new FormData()
  body.set('csrf', csrf)
  if (req.replace) {
    body.set('form_id', req.formId)
  } else {
    body.set('title', req.title ?? req.formId)
    body.set('for', req.context ?? 'person')
  }
  body.set('xlsx', new Blob([req.xlsx as BlobPart], {
    type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
  }), `${req.formId}.xlsx`)
  for (const file of req.media ?? []) body.append('media', file.blob, file.filename)

  const res = await send('check', { method: 'POST', body })
  const reviewed = new URL(res.url)
  if (res.ok && reviewed.pathname.endsWith('/forms/review')) return reviewed.href
  // The forms panel answers refusals with an HTML page; its message is the
  // red banner (fall back to the page's plain text).
  const page = await res.text()
  let text = ''
  try {
    const dom = new DOMParser().parseFromString(page, 'text/html')
    text = dom.querySelector('.banner.bad')?.textContent ?? dom.body.textContent ?? ''
  } catch {
    text = page.replace(/<[^>]+>/g, ' ')
  }
  text = text.replace(/\s+/g, ' ').trim()
  throw new ChtError(text.slice(0, 400) || `The CHT server answered ${res.status}.`, 'server')
}
