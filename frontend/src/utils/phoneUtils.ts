export function phoneDigits(value: string): string {
  return value.replace(/\D/g, '')
}

export function nationalPhoneDigits(value: string): string {
  const digits = phoneDigits(value)
  return digits.startsWith('55') && digits.length > 11
    ? digits.slice(2)
    : digits
}

export function formatBrazilPhone(value: string): string {
  const digits = nationalPhoneDigits(value).slice(0, 11)
  if (!digits) return ''
  if (digits.length <= 2) return `(${digits}`
  const ddd = digits.slice(0, 2)
  const local = digits.slice(2)
  if (local.length <= 4) return `(${ddd}) ${local}`
  if (local.length <= 8)
    return `(${ddd}) ${local.slice(0, 4)}-${local.slice(4)}`
  return `(${ddd}) ${local.slice(0, 1)} ${local.slice(1, 5)}-${local.slice(5)}`
}

export function validateBrazilPhone(value: string): string {
  const digits = nationalPhoneDigits(value)
  if (!digits) return ''
  if (digits.length !== 10 && digits.length !== 11)
    return 'Informe DDD e número com 10 ou 11 dígitos.'
  if (digits.startsWith('0')) return 'Informe um DDD válido.'
  return ''
}
