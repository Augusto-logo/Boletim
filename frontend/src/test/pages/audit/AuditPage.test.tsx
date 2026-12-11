import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { AuditPage } from '@pages/audit/AuditPage'
import * as auditServices from '@pages/audit/services'
import type {
  AuditEvent,
  AuditEventPage,
  AuditOptions,
} from '@pages/audit/types'

const options: AuditOptions = {
  actions: [
    { value: 'account.create', label: 'Criação de conta' },
    { value: 'course.create', label: 'Criação de curso' },
  ],
  results: [
    { value: 'success', label: 'Sucesso' },
    { value: 'failure', label: 'Falha' },
  ],
  target_types: [
    { value: 'user', label: 'Usuário' },
    { value: 'course', label: 'Curso' },
  ],
}

const event: AuditEvent = {
  id: 7,
  occurred_at: '2026-03-10T12:30:00',
  actor_user_id: 1,
  actor_username: 'admin',
  actor_display_name: 'Administrador',
  action: 'account.create',
  target_type: 'user',
  target_id: '12',
  target_label: 'Conta de Maria',
  result: 'success',
  metadata: { role: 'Usuário' },
}

function page(overrides: Partial<AuditEventPage> = {}): AuditEventPage {
  return {
    items: [event],
    page: 1,
    page_size: 25,
    total: 1,
    pages: 1,
    ...overrides,
  }
}

describe('AuditPage', () => {
  beforeEach(() => {
    vi.spyOn(auditServices, 'getAuditOptions').mockResolvedValue(options)
    vi.spyOn(auditServices, 'getAuditEvents').mockResolvedValue(page())
  })

  afterEach(() => {
    cleanup()
    vi.restoreAllMocks()
  })

  it('lists events with human labels and no write controls', async () => {
    render(<AuditPage />)

    expect(await screen.findByText('Conta de Maria')).toBeInTheDocument()
    expect(screen.getByText('Administrador')).toBeInTheDocument()
    expect(screen.getByText('@admin')).toBeInTheDocument()
    expect(screen.getAllByText('Criação de conta')).toHaveLength(2)
    expect(screen.getAllByText('Sucesso')).toHaveLength(2)
    expect(screen.getByText(/1 evento/)).toBeInTheDocument()
    expect(screen.getByText(/Página 1 de 1/)).toBeInTheDocument()
    expect(
      screen.queryByRole('button', {
        name: /excluir|editar|salvar|cadastrar/i,
      }),
    ).not.toBeInTheDocument()
  })

  it('applies combined filters and clears them', async () => {
    const user = userEvent.setup()
    const getAuditEvents = vi.mocked(auditServices.getAuditEvents)
    render(<AuditPage />)

    await screen.findByText('Conta de Maria')
    await screen.findByRole('option', { name: 'Criação de conta' })

    await user.type(screen.getByLabelText('Ator'), 'Admin')
    await user.selectOptions(screen.getByLabelText('Ação'), 'account.create')
    await user.selectOptions(screen.getByLabelText('Resultado'), 'success')
    await user.selectOptions(screen.getByLabelText('Tipo de alvo'), 'user')
    fireEvent.change(screen.getByLabelText('Data inicial'), {
      target: { value: '2026-03-10' },
    })
    fireEvent.change(screen.getByLabelText('Data final'), {
      target: { value: '2026-03-11' },
    })
    await user.type(screen.getByLabelText('Busca textual'), 'maria')
    await user.click(screen.getByRole('button', { name: 'Filtrar' }))

    await waitFor(() =>
      expect(getAuditEvents).toHaveBeenLastCalledWith({
        page: 1,
        pageSize: 25,
        actor: 'Admin',
        action: 'account.create',
        result: 'success',
        targetType: 'user',
        dateFrom: '2026-03-10',
        dateTo: '2026-03-11',
        q: 'maria',
      }),
    )

    await user.click(screen.getByRole('button', { name: 'Limpar filtros' }))

    await waitFor(() =>
      expect(getAuditEvents).toHaveBeenLastCalledWith({
        page: 1,
        pageSize: 25,
      }),
    )
    expect(screen.getByLabelText('Ator')).toHaveValue('')
    expect(screen.getByLabelText('Busca textual')).toHaveValue('')
  })

  it('paginates forward and backward', async () => {
    const user = userEvent.setup()
    const getAuditEvents = vi
      .mocked(auditServices.getAuditEvents)
      .mockResolvedValue(page({ total: 60, pages: 3 }))
    render(<AuditPage />)

    await screen.findByText('Conta de Maria')
    expect(screen.getByRole('button', { name: 'Anterior' })).toBeDisabled()
    await user.click(screen.getByRole('button', { name: 'Próxima' }))

    await waitFor(() =>
      expect(getAuditEvents).toHaveBeenLastCalledWith({
        page: 2,
        pageSize: 25,
      }),
    )
    await screen.findByRole('button', { name: 'Anterior' })
    await user.click(screen.getByRole('button', { name: 'Anterior' }))

    await waitFor(() =>
      expect(getAuditEvents).toHaveBeenLastCalledWith({
        page: 1,
        pageSize: 25,
      }),
    )
  })

  it('shows the empty state', async () => {
    vi.mocked(auditServices.getAuditEvents).mockResolvedValue(
      page({ items: [], total: 0, pages: 0 }),
    )
    render(<AuditPage />)

    expect(
      await screen.findByText('Nenhum evento de auditoria encontrado.'),
    ).toBeInTheDocument()
    expect(screen.getByText(/0 eventos/)).toBeInTheDocument()
    expect(screen.getByText(/Página 1 de 1/)).toBeInTheDocument()
  })

  it('shows a load error', async () => {
    vi.mocked(auditServices.getAuditEvents).mockRejectedValue(new Error('boom'))
    render(<AuditPage />)

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Não foi possível carregar os eventos de auditoria.',
    )
  })

  it('shows sanitized metadata without password or full phone', async () => {
    const user = userEvent.setup()
    vi.mocked(auditServices.getAuditEvents).mockResolvedValue(
      page({
        items: [
          {
            ...event,
            metadata: {
              password: 'segredo-que-nao-pode-aparecer',
              phone: '5511999999999',
              nested: { token: 'token-secreto', safe: 'valor seguro' },
            },
          },
        ],
      }),
    )
    render(<AuditPage />)

    await screen.findByText('Conta de Maria')
    await user.click(
      screen.getByRole('button', { name: 'Ver detalhes do evento 7' }),
    )

    expect(screen.getByText('5511*****9999')).toBeInTheDocument()
    expect(screen.getByText('valor seguro')).toBeInTheDocument()
    expect(
      screen.queryByText('segredo-que-nao-pode-aparecer'),
    ).not.toBeInTheDocument()
    expect(screen.queryByText('token-secreto')).not.toBeInTheDocument()
    expect(screen.queryByText('5511999999999')).not.toBeInTheDocument()
    expect(screen.queryByText(/password|token/i)).not.toBeInTheDocument()
  })
})
