import { useEffect, useRef } from 'react'
import { createPortal } from 'react-dom'
import { AlertCircle, CheckCircle2, X } from 'lucide-react'

export function Toast({ message, onClose, duration = 3500, variant = 'success' }: { message: string; onClose: () => void; duration?: number; variant?: 'success' | 'warning' }) {
  const onCloseRef = useRef(onClose)
  onCloseRef.current = onClose
  useEffect(() => {
    const timer = window.setTimeout(() => onCloseRef.current(), duration)
    return () => window.clearTimeout(timer)
  }, [duration, message])
  return createPortal(
    <div key={`${variant}:${message}:${duration}`} className="toast-surface fixed right-4 top-20 z-[80] flex w-[calc(100%_-_32px)] max-w-sm items-start gap-2.5 overflow-hidden rounded-lg border border-border bg-white px-3 py-2.5 pb-3 shadow-lg" role={variant === 'warning' ? 'alert' : 'status'}>
      {variant === 'warning' ? <AlertCircle className="mt-0.5 size-4 shrink-0 text-amber-600" /> : <CheckCircle2 className="mt-0.5 size-4 shrink-0 text-emerald-600" />}
      <p className="min-w-0 flex-1 text-sm font-medium leading-5">{message}</p>
      <button type="button" aria-label="Мэдэгдэл хаах" onClick={onClose} className="-mr-1 -mt-0.5 rounded p-1 text-muted hover:bg-surface"><X className="size-3.5" /></button>
      <div className="absolute inset-x-0 bottom-0 h-0.5 bg-surface"><div className={'toast-progress h-full w-full ' + (variant === 'warning' ? 'bg-amber-500' : 'bg-emerald-600')} style={{ animationDuration: `${duration}ms` }} /></div>
    </div>, document.body,
  )
}
