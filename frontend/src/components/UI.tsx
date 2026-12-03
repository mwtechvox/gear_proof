import type { ReactNode } from 'react'

export const card = 'rounded-xl border border-border bg-white shadow-sm'
export const input = 'mt-1 w-full rounded-lg border border-border bg-white px-3 py-2.5 text-sm'
export const button = 'inline-flex items-center justify-center rounded-lg bg-primary px-4 py-2.5 text-sm font-semibold text-white hover:bg-orange-600 disabled:opacity-50'
export const secondaryButton = 'inline-flex items-center justify-center rounded-lg border border-border bg-white px-4 py-2.5 text-sm font-medium hover:bg-surface'

export function PageHeader({ title, description, action }: { title: string; description?: string; action?: ReactNode }) {
  return <div className="mb-6 flex flex-wrap items-start justify-between gap-4"><div><h1 className="text-2xl font-bold tracking-tight">{title}</h1>{description && <p className="mt-1 text-sm text-muted">{description}</p>}</div>{action}</div>
}

export function Field({ label, name, type = 'text', required = true, defaultValue, min, accept, children }: { label: string; name: string; type?: string; required?: boolean; defaultValue?: string | number; min?: number; accept?: string; children?: ReactNode }) {
  return <label className="block text-sm font-medium">{label}{children ? <select className={input} name={name} required={required} defaultValue={defaultValue}>{children}</select> : <input className={input} name={name} type={type} required={required} defaultValue={defaultValue} min={min} accept={accept} />}</label>
}

export function Status({ value }: { value: string }) {
  const labels: Record<string, string> = { STOCK: 'Нөөцөд', OFFERED: 'Илгээсэн', REMOVED: 'Салгасан', REGISTERED: 'Бүртгэсэн', RECEIVED: 'Хүлээн авсан', INSTALLED: 'Суурилуулсан', SUBMITTED: 'Шийдвэр хүлээж байна', ACCEPTED: 'Зөвшөөрсөн', REJECTED: 'Татгалзсан' }
  const tone = value === 'ACCEPTED' || value === 'INSTALLED' ? 'bg-emerald-50 text-emerald-700' : value === 'REJECTED' ? 'bg-red-50 text-red-700' : 'bg-amber-50 text-amber-700'
  return <span className={`inline-flex rounded-full px-2.5 py-1 text-xs font-semibold ${tone}`}>{labels[value] || value}</span>
}

export function ErrorNotice({ error }: { error: string }) { return error ? <p className="rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</p> : null }
