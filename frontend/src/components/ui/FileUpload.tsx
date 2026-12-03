import { useRef, useState, type ChangeEvent, type DragEvent } from 'react'
import { FileText, UploadCloud, X } from 'lucide-react'

export function FileUpload({ accept, file, onChange }: { accept?: string; file: File | null; onChange: (file: File | null) => void }) {
  const [dragActive, setDragActive] = useState(false)
  const inputRef = useRef<HTMLInputElement>(null)
  function choose(event: ChangeEvent<HTMLInputElement>) { onChange(event.target.files?.[0] || null) }
  function drop(event: DragEvent<HTMLDivElement>) {
    event.preventDefault(); setDragActive(false)
    onChange(event.dataTransfer.files?.[0] || null)
  }
  return <div className={'rounded-lg border-2 border-dashed p-5 text-center ' + (dragActive ? 'border-primary bg-orange-50' : 'border-border')} onDragOver={event => { event.preventDefault(); setDragActive(true) }} onDragLeave={() => setDragActive(false)} onDrop={drop}>
    <input ref={inputRef} type="file" accept={accept} className="hidden" onChange={choose} />
    {file ? <div className="flex items-center justify-center gap-2 text-sm"><FileText className="size-5 text-primary" /><span className="max-w-[260px] truncate">{file.name}</span><button type="button" aria-label="Файл хасах" onClick={() => { onChange(null); if (inputRef.current) inputRef.current.value = '' }} className="rounded p-1 hover:bg-surface"><X className="size-4" /></button></div>
      : <div><UploadCloud className="mx-auto mb-2 size-6 text-muted" /><button type="button" onClick={() => inputRef.current?.click()} className="font-medium text-primary">PDF файл сонгох</button><p className="mt-1 text-xs text-muted">Эсвэл файлаа энд чирж оруулна.</p></div>}
  </div>
}
