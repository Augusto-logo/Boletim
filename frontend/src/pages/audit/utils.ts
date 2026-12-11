import type { AuditFilters, AuditOption, AuditQuery } from './types'

export const emptyAuditFilters: AuditFilters = {
  actor: '',
  action: '',
  result: '',
  targetType: '',
  dateFrom: '',
  dateTo: '',
  q: '',
}

export const actionLabels: Record<string, string> = {
  'account.create': 'Criação de conta',
  'account.update': 'Atualização de conta',
  'account.deactivate': 'Desativação de conta',
  'account.reactivate': 'Reativação de conta',
  'account.delete': 'Exclusão de conta',
  'account.password_reset': 'Redefinição de senha de conta',
  'course.create': 'Criação de curso',
  'course.update': 'Atualização de curso',
  'course.delete': 'Exclusão de curso',
  'batch.import': 'Importação de lote',
  'batch.delete': 'Exclusão de lote',
  'academic_period.update': 'Atualização do período letivo',
  'whatsapp.pairing': 'Pareamento do WhatsApp',
  'whatsapp.test': 'Teste de conexão do WhatsApp',
  'whatsapp.remove': 'Desvinculação do WhatsApp',
  'report_card.send': 'Envio de boletim',
}

export const resultLabels: Record<string, string> = {
  success: 'Sucesso',
  failure: 'Falha',
  uncertain: 'Incerto',
}

export const targetTypeLabels: Record<string, string> = {
  user: 'Usuário',
  course: 'Curso',
  batch: 'Lote',
  report_card: 'Boletim',
  academic_period: 'Período letivo',
  whatsapp_account: 'Conta do WhatsApp',
}

const SENSITIVE_KEY_PARTS = [
  'authorization',
  'content',
  'password',
  'pdf_bytes',
  'senha',
  'secret',
  'stack_trace',
  'token',
  'traceback',
]
const PHONE_KEYS = new Set([
  'phone',
  'phone_number',
  'telefone',
  'telefone_completo',
])

export function labelsFromOptions(
  fallback: Record<string, string>,
  options: AuditOption[],
): Record<string, string> {
  return {
    ...fallback,
    ...Object.fromEntries(options.map(({ value, label }) => [value, label])),
  }
}

export function filtersToQuery(
  filters: AuditFilters,
  page: number,
  pageSize: number,
): AuditQuery {
  const query: AuditQuery = { page, pageSize }
  if (filters.actor.trim()) query.actor = filters.actor.trim()
  if (filters.action.trim()) query.action = filters.action.trim()
  if (filters.result.trim()) query.result = filters.result.trim()
  if (filters.targetType.trim()) query.targetType = filters.targetType.trim()
  if (filters.dateFrom.trim()) query.dateFrom = filters.dateFrom.trim()
  if (filters.dateTo.trim()) query.dateTo = filters.dateTo.trim()
  if (filters.q.trim()) query.q = filters.q.trim()
  return query
}

export function formatAuditDateTime(value: string): string {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return new Intl.DateTimeFormat('pt-BR', {
    dateStyle: 'short',
    timeStyle: 'medium',
  }).format(date)
}

export function maskPhone(phone: string): string {
  const digits = phone.replace(/\D/g, '')
  if (digits.length < 8) return '*'.repeat(digits.length)
  if (digits.length === 11 && !digits.startsWith('55')) {
    return `55${digits.slice(0, 2)}${'*'.repeat(digits.length - 6)}${digits.slice(-4)}`
  }
  const prefixLength = digits.startsWith('55') ? 4 : 2
  return `${digits.slice(0, prefixLength)}${'*'.repeat(digits.length - prefixLength - 4)}${digits.slice(-4)}`
}

export function sanitizeMetadata(value: unknown): unknown {
  if (Array.isArray(value)) return value.map(sanitizeMetadata)
  if (value !== null && typeof value === 'object') {
    const sanitized: Record<string, unknown> = {}
    for (const [key, item] of Object.entries(value)) {
      const normalizedKey = key.toLocaleLowerCase('pt-BR')
      if (SENSITIVE_KEY_PARTS.some((part) => normalizedKey.includes(part))) {
        continue
      }
      if (
        PHONE_KEYS.has(normalizedKey) &&
        typeof item === 'string' &&
        !item.includes('*')
      ) {
        sanitized[key] = maskPhone(item)
      } else {
        sanitized[key] = sanitizeMetadata(item)
      }
    }
    return sanitized
  }
  if (
    typeof value === 'string' ||
    typeof value === 'number' ||
    typeof value === 'boolean' ||
    value === null
  ) {
    return value
  }
  return String(value)
}

export type MetadataEntry = {
  key: string
  value: string
}

export function metadataEntries(metadata: unknown): MetadataEntry[] {
  const entries: MetadataEntry[] = []

  function visit(value: unknown, prefix: string): void {
    if (Array.isArray(value)) {
      if (value.length === 0) {
        if (prefix) entries.push({ key: prefix, value: '[]' })
        return
      }
      value.forEach((item, index) =>
        visit(item, prefix ? `${prefix}[${index}]` : `[${index}]`),
      )
      return
    }
    if (value !== null && typeof value === 'object') {
      const record = value as Record<string, unknown>
      const keys = Object.keys(record)
      if (keys.length === 0) {
        if (prefix) entries.push({ key: prefix, value: '{}' })
        return
      }
      keys.forEach((key) =>
        visit(record[key], prefix ? `${prefix}.${key}` : key),
      )
      return
    }
    if (!prefix) return
    if (value === null) {
      entries.push({ key: prefix, value: '—' })
    } else if (typeof value === 'boolean') {
      entries.push({ key: prefix, value: value ? 'Sim' : 'Não' })
    } else {
      entries.push({ key: prefix, value: String(value) })
    }
  }

  visit(sanitizeMetadata(metadata), '')
  return entries
}

export function resultBadgeClass(result: string): string {
  if (result === 'success') return 'bg-[#edf8f1] text-[#2d7752]'
  if (result === 'failure') return 'bg-[#fff0ef] text-[#a43e3e]'
  if (result === 'uncertain') return 'bg-[#fff7e6] text-[#8a5c12]'
  return 'bg-[#edf3f6] text-[#52616e]'
}

export function resultBadgeLabel(result: string): string {
  return resultLabels[result] ?? result
}
