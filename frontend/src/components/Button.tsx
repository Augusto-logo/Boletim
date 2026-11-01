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
      ? 'border-transparent bg-[#18354c] text-white hover:bg-[#102b40] disabled:cursor-wait disabled:opacity-60'
      : 'border-[#d8e0e6] bg-white text-[#506071]'

  return (
    <button
      className={`inline-flex items-center justify-center gap-2 rounded-[7px] border px-[15px] py-[10px] text-xs font-semibold ${variantClasses} ${fullWidth ? `min-h-[43px] w-full` : ''} ${className}`}
      {...props}
    />
  )
}
