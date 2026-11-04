import type { InputHTMLAttributes } from 'react'

type TextInputProps = InputHTMLAttributes<HTMLInputElement>

export function TextInput({
  className = '',
  variant = 'default',
  ...props
}: TextInputProps & { variant?: 'default' | 'compact' }) {
  return (
    <input
      className={`${
        variant === 'default'
          ? `border-boletim-border bg-boletim-surface text-boletim-text focus:border-boletim-teal focus:ring-boletim-teal/10 h-10 w-full rounded-md border px-[11px] text-xs font-normal outline-none focus:ring-[3px]`
          : `text-boletim-text h-[38px] w-full border-0 bg-transparent pl-0 text-xs font-normal outline-none`
      } ${className}`}
      {...props}
    />
  )
}
