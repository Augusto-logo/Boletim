type FieldErrorProps = {
  children: string
  id?: string
}

export function FieldError({ children, id }: FieldErrorProps) {
  return (
    <small
      id={id}
      className="text-boletim-error mt-1 text-[11px] font-medium"
      role="alert"
    >
      {children}
    </small>
  )
}
