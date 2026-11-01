import type { HTMLAttributes, ReactNode } from 'react'

type FeedbackMessageProps = HTMLAttributes<HTMLParagraphElement> & {
  children: ReactNode
  variant: 'error' | 'success'
}

export function FeedbackMessage({
  children,
  className = '',
  variant,
  ...props
}: FeedbackMessageProps) {
  const variantClasses =
    variant === 'error'
      ? 'bg-[#fff0ef] text-[#a43e3e]'
      : 'bg-[#edf8f1] text-[#2d7752]'

  return (
    <p
      className={`m-0 rounded-md px-3 py-[10px] text-xs/6 ${variantClasses} ${className}`}
      role={variant === 'error' ? 'alert' : 'status'}
      {...props}
    >
      {children}
    </p>
  )
}
