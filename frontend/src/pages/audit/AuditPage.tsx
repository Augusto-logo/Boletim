import { Fragment, useEffect, useMemo, useState, type SubmitEvent } from 'react'
import { ChevronDown, ChevronUp, FilterX, Search } from 'lucide-react'

import { Button } from '@components/Button'
import { FeedbackMessage } from '@components/FeedbackMessage'
import { TextInput } from '@components/TextInput'
import { errorMessage } from '@utils/errors'
import { getAuditEvents, getAuditOptions } from './services'
import type {
  AuditEvent,
  AuditEventPage,
  AuditFilters,
  AuditOptions,
} from './types'
import {
  actionLabels,
  emptyAuditFilters,
  filtersToQuery,
  formatAuditDateTime,
  labelsFromOptions,
  metadataEntries,
  resultBadgeClass,
  resultBadgeLabel,
  targetTypeLabels,
} from './utils'

const PAGE_SIZE = 25
const selectClass =
  'border-boletim-border bg-boletim-surface text-boletim-text h-10 w-full rounded-md border px-3 text-xs disabled:cursor-not-allowed disabled:opacity-60'
const filterLabelClass =
  'text-boletim-text flex flex-col gap-[7px] text-xs font-semibold'

export function AuditPage() {
  const [options, setOptions] = useState<AuditOptions | null>(null)
  const [optionsError, setOptionsError] = useState('')
  const [draft, setDraft] = useState<AuditFilters>({ ...emptyAuditFilters })
  const [filters, setFilters] = useState<AuditFilters>({ ...emptyAuditFilters })
  const [page, setPage] = useState(1)
  const [data, setData] = useState<AuditEventPage | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [expandedEventId, setExpandedEventId] = useState<number | null>(null)

  useEffect(() => {
    let active = true
    getAuditOptions()
      .then((value) => {
        if (!active) return
        setOptions(value)
        setOptionsError('')
      })
      .catch(() => {
        if (!active) return
        setOptionsError('Não foi possível carregar as opções de filtro.')
      })
    return () => {
      active = false
    }
  }, [])

  useEffect(() => {
    let active = true
    setLoading(true)
    setError('')
    getAuditEvents(filtersToQuery(filters, page, PAGE_SIZE))
      .then((value) => {
        if (!active) return
        setData(value)
        setExpandedEventId(null)
      })
      .catch((failure) => {
        if (!active) return
        setError(
          errorMessage(
            failure,
            'Não foi possível carregar os eventos de auditoria.',
          ),
        )
        setData(null)
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [filters, page])

  const resolvedActionLabels = useMemo(
    () => labelsFromOptions(actionLabels, options?.actions ?? []),
    [options],
  )
  const resolvedTargetTypeLabels = useMemo(
    () => labelsFromOptions(targetTypeLabels, options?.target_types ?? []),
    [options],
  )
  const totalPages = Math.max(data?.pages ?? 1, 1)

  function updateDraft(field: keyof AuditFilters, value: string) {
    setDraft((current) => ({ ...current, [field]: value }))
  }

  function applyFilters(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    setPage(1)
    setFilters({ ...draft })
  }

  function clearFilters() {
    setDraft({ ...emptyAuditFilters })
    setFilters({ ...emptyAuditFilters })
    setPage(1)
  }

  function toggleEvent(eventId: number) {
    setExpandedEventId((current) => (current === eventId ? null : eventId))
  }

  return (
    <div className="mx-auto max-w-295">
      <div className="mb-7 flex items-end justify-between gap-6 max-[620px]:mb-5 max-[620px]:flex-col max-[620px]:items-start max-[620px]:gap-[13px]">
        <div>
          <span className="text-boletim-muted text-[10px] font-bold tracking-[1.05px]">
            SEGURANÇA E RASTREABILIDADE
          </span>
          <h1 className="text-boletim-navy my-2 mb-1.5 text-[29px] font-bold tracking-[-0.8px] max-[620px]:text-[25px]">
            Auditoria
          </h1>
          <p className="text-boletim-muted m-0 text-[13px] leading-[1.65]">
            Consulte as ações de gestão e as tentativas de envio registradas
            pelo sistema.
          </p>
        </div>
      </div>

      <form
        className="border-boletim-border bg-boletim-surface mb-5 rounded-[11px] border p-5 shadow-sm max-[620px]:p-4"
        onSubmit={applyFilters}
      >
        <div className="grid grid-cols-4 gap-3 max-[1100px]:grid-cols-2 max-[620px]:grid-cols-1">
          <label className={filterLabelClass}>
            Ator
            <TextInput
              aria-label="Ator"
              autoComplete="off"
              placeholder="Username ou nome"
              value={draft.actor}
              onChange={(event) => updateDraft('actor', event.target.value)}
            />
          </label>
          <label className={filterLabelClass}>
            Ação
            <select
              aria-label="Ação"
              className={selectClass}
              value={draft.action}
              onChange={(event) => updateDraft('action', event.target.value)}
            >
              <option value="">Todas</option>
              {(options?.actions ?? []).map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </label>
          <label className={filterLabelClass}>
            Resultado
            <select
              aria-label="Resultado"
              className={selectClass}
              value={draft.result}
              onChange={(event) => updateDraft('result', event.target.value)}
            >
              <option value="">Todos</option>
              {(options?.results ?? []).map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </label>
          <label className={filterLabelClass}>
            Tipo de alvo
            <select
              aria-label="Tipo de alvo"
              className={selectClass}
              value={draft.targetType}
              onChange={(event) =>
                updateDraft('targetType', event.target.value)
              }
            >
              <option value="">Todos</option>
              {(options?.target_types ?? []).map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </label>
          <label className={filterLabelClass}>
            Data inicial
            <TextInput
              aria-label="Data inicial"
              type="date"
              value={draft.dateFrom}
              onChange={(event) => updateDraft('dateFrom', event.target.value)}
            />
          </label>
          <label className={filterLabelClass}>
            Data final
            <TextInput
              aria-label="Data final"
              type="date"
              value={draft.dateTo}
              onChange={(event) => updateDraft('dateTo', event.target.value)}
            />
          </label>
          <label
            className={`${filterLabelClass} col-span-2 max-[1100px]:col-span-2 max-[620px]:col-span-1`}
          >
            Busca textual
            <TextInput
              aria-label="Busca textual"
              autoComplete="off"
              placeholder="Alvo, username ou nome do ator"
              value={draft.q}
              onChange={(event) => updateDraft('q', event.target.value)}
            />
          </label>
        </div>
        <div className="mt-4 flex flex-wrap gap-2">
          <Button type="submit">
            <Search size={16} /> Filtrar
          </Button>
          <Button type="button" variant="secondary" onClick={clearFilters}>
            <FilterX size={16} /> Limpar filtros
          </Button>
        </div>
        {optionsError && (
          <FeedbackMessage variant="error" className="mt-3">
            {optionsError}
          </FeedbackMessage>
        )}
      </form>

      {error && (
        <FeedbackMessage variant="error" className="mb-4">
          {error}
        </FeedbackMessage>
      )}

      {loading ? (
        <p
          className="border-boletim-border bg-boletim-surface text-boletim-muted m-0 rounded-[11px] border p-6 text-xs"
          role="status"
        >
          Carregando eventos de auditoria…
        </p>
      ) : (
        data && (
          <section className="border-boletim-border bg-boletim-surface overflow-hidden rounded-[11px] border shadow-sm">
            <div className="overflow-x-auto">
              <table className="w-full min-w-[860px] border-collapse text-left text-xs">
                <thead>
                  <tr className="border-boletim-border border-b bg-[#f7f9fa] text-[10px] tracking-[0.6px] text-[#7b8996] uppercase">
                    <th className="px-4 py-3 font-bold">Data/hora</th>
                    <th className="px-4 py-3 font-bold">Ator</th>
                    <th className="px-4 py-3 font-bold">Ação</th>
                    <th className="px-4 py-3 font-bold">Alvo</th>
                    <th className="px-4 py-3 font-bold">Resultado</th>
                    <th className="px-4 py-3 text-right font-bold">Detalhes</th>
                  </tr>
                </thead>
                <tbody>
                  {data.items.length === 0 ? (
                    <tr>
                      <td
                        className="text-boletim-muted px-4 py-8 text-center"
                        colSpan={6}
                      >
                        Nenhum evento de auditoria encontrado.
                      </td>
                    </tr>
                  ) : (
                    data.items.map((event) => (
                      <AuditEventRow
                        key={event.id}
                        event={event}
                        actionLabel={
                          resolvedActionLabels[event.action] ?? event.action
                        }
                        targetTypeLabel={
                          resolvedTargetTypeLabels[event.target_type] ??
                          event.target_type
                        }
                        expanded={expandedEventId === event.id}
                        onToggle={() => toggleEvent(event.id)}
                      />
                    ))
                  )}
                </tbody>
              </table>
            </div>
            <div className="border-boletim-border flex items-center justify-between gap-3 border-t px-4 py-3 max-[620px]:flex-col max-[620px]:items-start">
              <p className="text-boletim-muted m-0 text-[11px]">
                {data.total} evento{data.total === 1 ? '' : 's'} · Página {page}{' '}
                de {totalPages}
              </p>
              <div className="flex gap-2">
                <Button
                  type="button"
                  variant="secondary"
                  disabled={page <= 1}
                  onClick={() => setPage((current) => current - 1)}
                >
                  Anterior
                </Button>
                <Button
                  type="button"
                  variant="secondary"
                  disabled={page >= totalPages}
                  onClick={() => setPage((current) => current + 1)}
                >
                  Próxima
                </Button>
              </div>
            </div>
          </section>
        )
      )}
    </div>
  )
}

type AuditEventRowProps = {
  event: AuditEvent
  actionLabel: string
  targetTypeLabel: string
  expanded: boolean
  onToggle: () => void
}

function AuditEventRow({
  event,
  actionLabel,
  targetTypeLabel,
  expanded,
  onToggle,
}: AuditEventRowProps) {
  const entries = metadataEntries(event.metadata)
  const detailsId = `audit-event-metadata-${event.id}`

  return (
    <Fragment>
      <tr className="border-boletim-border border-b last:border-0">
        <td className="text-boletim-muted px-4 py-3 whitespace-nowrap">
          <time dateTime={event.occurred_at}>
            {formatAuditDateTime(event.occurred_at)}
          </time>
        </td>
        <td className="px-4 py-3">
          <span className="text-boletim-text block font-semibold">
            {event.actor_display_name || event.actor_username}
          </span>
          <span className="text-boletim-muted block text-[11px]">
            @{event.actor_username}
          </span>
        </td>
        <td className="text-boletim-text px-4 py-3">{actionLabel}</td>
        <td className="px-4 py-3">
          <span className="text-boletim-text block">{event.target_label}</span>
          <span className="text-boletim-muted block text-[11px]">
            {targetTypeLabel}
          </span>
        </td>
        <td className="px-4 py-3">
          <span
            className={`inline-flex rounded-full px-2 py-[3px] text-[10px] font-bold ${resultBadgeClass(event.result)}`}
          >
            {resultBadgeLabel(event.result)}
          </span>
        </td>
        <td className="px-4 py-3 text-right">
          <button
            type="button"
            className="text-boletim-teal hover:text-boletim-navy inline-flex cursor-pointer items-center gap-1 rounded-md border-0 bg-transparent p-1 text-[11px] font-semibold"
            aria-expanded={expanded}
            aria-controls={detailsId}
            aria-label={`${expanded ? 'Ocultar' : 'Ver'} detalhes do evento ${event.id}`}
            onClick={onToggle}
          >
            {expanded ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
            Detalhes
          </button>
        </td>
      </tr>
      {expanded && (
        <tr
          id={detailsId}
          className="border-boletim-border border-b last:border-0"
        >
          <td className="bg-[#fbfcfd] px-5 py-4" colSpan={6}>
            {entries.length === 0 ? (
              <p className="text-boletim-muted m-0 text-[11px]">
                Nenhum metadado registrado.
              </p>
            ) : (
              <dl className="m-0 grid grid-cols-[minmax(140px,220px)_1fr] gap-x-4 gap-y-2 text-[11px]">
                {entries.map((entry, index) => (
                  <Fragment key={`${entry.key}-${index}`}>
                    <dt className="text-boletim-muted font-semibold break-all">
                      {entry.key}
                    </dt>
                    <dd className="text-boletim-text m-0 break-all">
                      {entry.value}
                    </dd>
                  </Fragment>
                ))}
              </dl>
            )}
          </td>
        </tr>
      )}
    </Fragment>
  )
}
