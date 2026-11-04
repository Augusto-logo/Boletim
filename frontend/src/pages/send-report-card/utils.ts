export function normalizeDdd(value: string): string {
  return value.replace(/\D/g, '').slice(0, 2)
}

export function normalizeLocalPhone(value: string): string {
  return value.replace(/\D/g, '').slice(0, 9)
}

export function validResponsiblePhone(
  ddd: string,
  localPhone: string,
): boolean {
  return (
    ddd.length === 2 && (localPhone.length === 8 || localPhone.length === 9)
  )
}

export function responsiblePhone(ddd: string, localPhone: string): string {
  return `55${ddd}${localPhone}`
}
