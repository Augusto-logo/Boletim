import { api } from '@api/client'
import type { AuditEventPage, AuditOptions, AuditQuery } from './types'

export async function getAuditEvents(
  query: AuditQuery,
): Promise<AuditEventPage> {
  const params: Record<string, string | number> = {
    page: query.page,
    page_size: query.pageSize,
  }
  const filters: Array<[string, string | undefined]> = [
    ['actor', query.actor],
    ['action', query.action],
    ['result', query.result],
    ['target_type', query.targetType],
    ['date_from', query.dateFrom],
    ['date_to', query.dateTo],
    ['q', query.q],
  ]
  for (const [name, value] of filters) {
    const trimmed = value?.trim()
    if (trimmed) params[name] = trimmed
  }

  const { data } = await api.get<AuditEventPage>('/audit-events', { params })
  return data
}

export async function getAuditOptions(): Promise<AuditOptions> {
  const { data } = await api.get<AuditOptions>('/audit-events/options')
  return data
}
