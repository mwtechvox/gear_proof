import React from 'react'
import { Search, X } from 'lucide-react'

interface SearchInputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  onClear?: () => void
}

export const SearchInput = React.forwardRef<HTMLInputElement, SearchInputProps>(
  ({ className = '', value, onClear, ...props }, ref) => <div className="relative flex w-full max-w-md items-center">
    <Search className="absolute left-3 size-4 text-muted" />
    <input ref={ref} className={`h-[42px] w-full rounded-lg border border-border bg-white py-2 pl-9 pr-9 text-sm focus:border-primary focus:outline-none ${className}`} value={value} {...props} />
    {value && onClear && <button type="button" onClick={onClear} aria-label="Хайлтыг цэвэрлэх" className="absolute right-2 rounded p-1.5 text-muted hover:bg-surface"><X className="size-4" /></button>}
  </div>,
)
SearchInput.displayName = 'SearchInput'
