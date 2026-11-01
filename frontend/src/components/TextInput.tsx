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
          ? `h-10 w-full rounded-md border border-[#dce3e8] bg-white px-[11px] text-xs font-normal text-[#344657] outline-none focus:border-[#6c92aa] focus:ring-[3px] focus:ring-[#254b6310]`
          : `h-[38px] w-full border-0 bg-transparent pl-0 text-xs font-normal text-[#344657] outline-none`
      } ${className}`}
      {...props}
    />
  )
}
