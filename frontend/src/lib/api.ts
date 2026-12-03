export class ApiError extends Error {
  constructor(message: string, public status: number) { super(message) }
}

async function request<T>(path: string, method = 'GET', body?: unknown): Promise<T> {
  const headers: Record<string, string> = {}
  if (method !== 'GET') {
    const csrf = await fetch('/api/auth/csrf/', { credentials: 'include' }).then(response => response.json())
    headers['X-CSRFToken'] = csrf.csrfToken
    if (!(body instanceof FormData)) headers['Content-Type'] = 'application/json'
  }
  const response = await fetch(path, {
    method, credentials: 'include', headers,
    body: body instanceof FormData ? body : body === undefined ? undefined : JSON.stringify(body),
  })
  const data = await response.json().catch(() => null)
  if (!response.ok) {
    const detail = data?.detail || Object.values(data || {})[0]
    throw new ApiError(typeof detail === 'string' ? detail : 'Хүсэлт амжилтгүй боллоо.', response.status)
  }
  return data as T
}

export const get = <T,>(path: string) => request<T>(path)
export const post = <T,>(path: string, body: unknown) => request<T>(path, 'POST', body)

export function localDate() {
  const date = new Date()
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`
}
