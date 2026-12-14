import { MemoryRouter } from 'react-router-dom'
import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import App from '@/App'
import { AuthContext } from '@/auth/AuthContext'
import type { User } from '@/auth/types'

vi.mock('@pages/dashboard/services', () => ({
  getDashboardSummary: vi.fn().mockResolvedValue({ user_count: 2 }),
}))

vi.mock('@api/whatsapp', () => ({
  getWhatsAppStatus: vi.fn().mockResolvedValue({
    status: 'connected',
    phone_number: '+5533998605771',
  }),
}))

vi.mock('@pages/audit/services', () => ({
  getAuditEvents: vi.fn().mockResolvedValue({
    items: [],
    page: 1,
    page_size: 25,
    total: 0,
    pages: 0,
  }),
  getAuditOptions: vi.fn().mockResolvedValue({
    actions: [],
    results: [],
    target_types: [],
  }),
}))

const temporarySuperUser: User = {
  id: 5,
  username: 'admin',
  display_name: 'Admin Exemplo',
  must_change_password: true,
  is_active: true,
  is_super_user: true,
}

const superUser: User = {
  ...temporarySuperUser,
  must_change_password: false,
}

const user: User = {
  id: 6,
  username: 'servidor',
  display_name: 'Usuário Exemplo',
  must_change_password: false,
  is_active: true,
  is_super_user: false,
}

function renderApp(path: string, currentUser: User = temporarySuperUser) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AuthContext.Provider
        value={{
          user: currentUser,
          loading: false,
          refresh: vi.fn(),
          login: vi.fn(),
          logout: vi.fn(),
        }}
      >
        <App />
      </AuthContext.Provider>
    </MemoryRouter>,
  )
}

describe('App access routes', () => {
  afterEach(cleanup)

  it('allows a temporary-password user to see the dashboard notice', () => {
    renderApp('/painel')

    expect(
      screen.getByRole('heading', { name: 'Olá, Admin Exemplo' }),
    ).toBeInTheDocument()
    expect(
      screen.getByText(/Sua senha inicial ainda não foi alterada/),
    ).toBeInTheDocument()
  })

  it('keeps Superusuário pages behind the initial-password change', () => {
    renderApp('/usuarios')

    expect(
      screen.getByRole('heading', { name: 'Defina sua senha' }),
    ).toBeInTheDocument()
  })

  it('requires an initial-password change before opening the sending form', () => {
    renderApp('/enviar-boletins')

    expect(
      screen.getByRole('heading', { name: 'Defina sua senha' }),
    ).toBeInTheDocument()
  })

  it('shows the Superusuário dashboard and menu entries', () => {
    renderApp('/painel', superUser)

    expect(
      screen.getByRole('heading', { name: 'Olá, Admin Exemplo' }),
    ).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Usuários' })).toHaveAttribute(
      'href',
      '/usuarios',
    )
    expect(screen.getByRole('link', { name: 'Boletins' })).toHaveAttribute(
      'href',
      '/boletins',
    )
    expect(screen.getByRole('link', { name: 'Auditoria' })).toHaveAttribute(
      'href',
      '/auditoria',
    )
  })

  it('opens the audit page for the Superusuário', async () => {
    renderApp('/auditoria', superUser)

    expect(
      await screen.findByRole('heading', { name: 'Auditoria' }),
    ).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Auditoria' })).toHaveAttribute(
      'href',
      '/auditoria',
    )
  })

  it('shows only the sending card to a Usuário', () => {
    renderApp('/painel', user)

    expect(
      screen.getByRole('heading', { name: 'Olá, Usuário Exemplo' }),
    ).toBeInTheDocument()
    expect(
      screen.getByRole('heading', { name: 'Formulário de envio de boletins' }),
    ).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: 'Usuários' })).toBeNull()
    expect(screen.queryByRole('link', { name: 'Boletins' })).toBeNull()
    expect(screen.queryByRole('link', { name: 'Auditoria' })).toBeNull()
  })

  it('redirects a Usuário away from Superusuário-only routes', () => {
    renderApp('/usuarios', user)

    expect(
      screen.getByRole('heading', { name: 'Olá, Usuário Exemplo' }),
    ).toBeInTheDocument()
  })

  it('redirects a Usuário away from the audit route', () => {
    renderApp('/auditoria', user)

    expect(
      screen.getByRole('heading', { name: 'Olá, Usuário Exemplo' }),
    ).toBeInTheDocument()
    expect(
      screen.queryByRole('heading', { name: 'Auditoria' }),
    ).not.toBeInTheDocument()
  })
})
