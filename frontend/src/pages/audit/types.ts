export type AuditOption = {
  value: string
  label: string
}

export type AuditOptions = {
  actions: AuditOption[]
  results: AuditOption[]
  target_types: AuditOption[]
}

export type AuditEvent = {
  id: number
  occurred_at: string
  actor_user_id: number | null
  actor_username: string
  actor_display_name: string | null
  action: string
  target_type: string
  target_id: string | null
  target_label: string
  result: string
  metadata: Record<string, unknown>
}

export type AuditEventPage = {
  items: AuditEvent[]
  page: number
  page_size: number
  total: number
  pages: number
}

export type AuditFilters = {
  actor: string
  action: string
  result: string
  targetType: string
  dateFrom: string
  dateTo: string
  q: string
}

export type AuditQuery = {
  page: number
  pageSize: number
  actor?: string
  action?: string
  result?: string
  targetType?: string
  dateFrom?: string
  dateTo?: string
  q?: string
}
