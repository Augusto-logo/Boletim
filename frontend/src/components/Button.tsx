import type { ButtonHTMLAttributes } from 'react'

type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: 'primary' | 'secondary'
  fullWidth?: boolean
}

export function Button({
  className = '',
  variant = 'primary',
  fullWidth = false,
  ...props
}: ButtonProps) {
  const variantClasses =
    variant === 'primary'
      ? 'cursor-pointer border-transparent bg-boletim-teal text-white hover:bg-boletim-navy-dark disabled:cursor-not-allowed disabled:opacity-60'
      : 'cursor-pointer border-boletim-border bg-boletim-surface text-boletim-muted hover:bg-boletim-border hover:text-boletim-navy disabled:cursor-not-allowed disabled:opacity-60'

  return (
    <button
      className={`inline-flex items-center justify-center gap-2 rounded-[7px] border px-[15px] py-[10px] text-xs font-semibold ${variantClasses} ${fullWidth ? `min-h-[43px] w-full` : ''} ${className}`}
      {...props}
    />
  )
}
