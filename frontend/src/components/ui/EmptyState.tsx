import { Search, type LucideIcon } from 'lucide-react'

export function EmptyState({ title, description, icon: Icon = Search }: { title: string; description?: string; icon?: LucideIcon }) {
  return <div className="flex flex-col items-center justify-center px-4 py-12 text-center"><div className="mb-4 flex size-12 items-center justify-center rounded-full bg-surface text-muted"><Icon className="size-5" /></div><h3 className="font-semibold">{title}</h3>{description && <p className="mt-1 max-w-sm text-sm text-muted">{description}</p>}</div>
}
