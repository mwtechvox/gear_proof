import { useEffect, useRef, type ReactNode } from 'react'
import { createPortal } from 'react-dom'
import { X } from 'lucide-react'
import { button, secondaryButton } from '../UI'

export function Wizard({ title, steps, step, busy, error, onClose, onBack, onNext, onSubmit, children }: {
  title: string; steps: string[]; step: number; busy?: boolean; error?: string;
  onClose: () => void; onBack: () => void; onNext: () => void; onSubmit: () => void; children: ReactNode;
}) {
  const dialogRef = useRef<HTMLDivElement>(null)
  const onCloseRef = useRef(onClose)
  onCloseRef.current = onClose
  useEffect(() => {
    const previous = document.activeElement as HTMLElement | null
    const overflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    dialogRef.current?.focus()
    const keydown = (event: KeyboardEvent) => { if (event.key === 'Escape' && !busy) onCloseRef.current() }
    document.addEventListener('keydown', keydown)
    return () => { document.body.style.overflow = overflow; document.removeEventListener('keydown', keydown); previous?.focus() }
  }, [busy])
  return createPortal(<div className="fixed inset-0 z-[90] flex items-center justify-center bg-slate-950/50 p-3 sm:p-6">
    <div ref={dialogRef} tabIndex={-1} role="dialog" aria-modal="true" aria-label={title} className="flex max-h-[92dvh] w-full max-w-2xl flex-col rounded-xl bg-white shadow-xl outline-none">
      <header className="flex items-start justify-between gap-3 border-b border-border px-5 py-4"><div><h2 className="text-lg font-semibold">{title}</h2><p className="mt-1 text-sm text-muted">Алхам {step + 1} / {steps.length}</p></div><button type="button" disabled={busy} aria-label="Хаах" onClick={onClose} className="rounded p-2 hover:bg-surface"><X className="size-5" /></button></header>
      <nav className="grid gap-2 border-b border-border px-5 py-3 sm:grid-cols-3" aria-label="Саналын алхмууд">{steps.map((label, index) => <span key={label} aria-current={step === index ? 'step' : undefined} className={'rounded-lg px-3 py-2 text-sm ' + (step === index ? 'bg-orange-50 font-semibold text-primary' : 'bg-surface text-muted')}>{index + 1}. {label}</span>)}</nav>
      <div className="overflow-y-auto p-5">{children}{error && <p role="alert" className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</p>}</div>
      <footer className="flex items-center justify-between gap-3 border-t border-border px-5 py-4"><button type="button" disabled={busy} onClick={step === 0 ? onClose : onBack} className={secondaryButton}>{step === 0 ? 'Болих' : 'Буцах'}</button><button type="button" disabled={busy} onClick={step === steps.length - 1 ? onSubmit : onNext} className={button}>{busy ? 'Түр хүлээнэ үү...' : step === steps.length - 1 ? 'Санал илгээх' : 'Үргэлжлүүлэх'}</button></footer>
    </div>
  </div>, document.body)
}
