import { MemoryRouter } from 'react-router-dom'
import { cleanup, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { AuthContext } from '@/auth/AuthContext'
import type { User } from '@/auth/types'
import { getWhatsAppStatus } from '@api/whatsapp'
import { getDashboardSummary } from '@pages/dashboard/services'
import { SuperUserDashboardPage } from '@pages/dashboard/SuperUserDashboardPage'

vi.mock('@pages/dashboard/services', () => ({
  getDashboardSummary: vi.fn(),
}))

vi.mock('@api/whatsapp', () => ({
  getWhatsAppStatus: vi.fn(),
}))

const admin: User = {
  id: 1,
  username: 'admin',
  display_name: 'Superusuário',
  must_change_password: false,
  is_active: true,
  is_super_user: true,
}

function renderDashboard(user: User = admin) {
  return render(
    <MemoryRouter>
      <AuthContext.Provider
        value={{
          user,
          loading: false,
          refresh: vi.fn(),
          login: vi.fn(),
          logout: vi.fn(),
        }}
      >
        <SuperUserDashboardPage />
      </AuthContext.Provider>
    </MemoryRouter>,
  )
}

describe('SuperUserDashboardPage', () => {
  beforeEach(() => {
    vi.mocked(getWhatsAppStatus).mockResolvedValue({
      status: 'connected',
      phone_number: '+5533998605771',
    })
  })

  afterEach(() => {
    cleanup()
    vi.restoreAllMocks()
  })

  it('shows the three Superusuário cards and the user count', async () => {
    vi.mocked(getDashboardSummary).mockResolvedValue({ user_count: 4 })
    renderDashboard()

    expect(
      screen.getByText('Gerenciamento de Usuários e boletins.'),
    ).toBeInTheDocument()
    expect(
      screen.getByRole('heading', { name: 'Gerenciar boletins' }),
    ).toBeInTheDocument()
    expect(
      screen.getByRole('heading', { name: 'Gerenciar Usuários' }),
    ).toBeInTheDocument()
    expect(
      screen.getByRole('heading', { name: 'Formulário de envio de boletins' }),
    ).toBeInTheDocument()
    await waitFor(() => expect(screen.getByText('4')).toBeInTheDocument())
    expect(
      screen.getByRole('link', { name: /Acessar boletins/ }),
    ).toHaveAttribute('href', '/boletins')
    expect(screen.getByRole('link', { name: /Ver Usuários/ })).toHaveAttribute(
      'href',
      '/usuarios',
    )
    expect(
      screen.getByRole('link', { name: /Abrir formulário/ }),
    ).toHaveAttribute('href', '/enviar-boletins')
  })

  it('shows the initial-password notice with a direct link', () => {
    vi.mocked(getDashboardSummary).mockResolvedValue({ user_count: 0 })
    renderDashboard({ ...admin, must_change_password: true })

    expect(
      screen.getByText(/Sua senha inicial ainda não foi alterada/),
    ).toBeInTheDocument()
    expect(
      screen.getByRole('link', { name: 'Trocar senha inicial' }),
    ).toHaveAttribute('href', '/definir-senha')
  })

  it('shows the institutional WhatsApp notice when no number is registered', async () => {
    vi.mocked(getDashboardSummary).mockResolvedValue({ user_count: 0 })
    vi.mocked(getWhatsAppStatus).mockResolvedValue({
      status: 'not_configured',
      phone_number: null,
    })
    renderDashboard()

    expect(
      await screen.findByText(/Nenhum telefone institucional está registrado/),
    ).toBeInTheDocument()
    expect(
      screen.getByRole('link', { name: 'Cadastrar número' }),
    ).toHaveAttribute('href', '/perfil')
  })

  it('hides the institutional WhatsApp notice while the number is registered', async () => {
    vi.mocked(getDashboardSummary).mockResolvedValue({ user_count: 0 })
    renderDashboard()

    await waitFor(() => expect(getWhatsAppStatus).toHaveBeenCalled())
    expect(
      screen.queryByText(/Nenhum telefone institucional está registrado/),
    ).toBeNull()
  })
})
