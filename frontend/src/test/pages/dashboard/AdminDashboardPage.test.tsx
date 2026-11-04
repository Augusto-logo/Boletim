import { MemoryRouter } from 'react-router-dom'
import { render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { AuthContext } from '@/auth/AuthContext'
import type { User } from '@/auth/types'
import { AdminDashboardPage } from '@pages/dashboard/AdminDashboardPage'
import { getDashboardSummary } from '@pages/dashboard/services'

vi.mock('@pages/dashboard/services', () => ({
  getDashboardSummary: vi.fn(),
}))

const admin: User = {
  id: 1,
  username: 'admin',
  display_name: 'Admin Example',
  role: 'administrator',
  must_change_password: false,
  is_active: true,
  phone_number: null,
  is_super_user: false,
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
        <AdminDashboardPage />
      </AuthContext.Provider>
    </MemoryRouter>,
  )
}

describe('AdminDashboardPage', () => {
  afterEach(() => vi.restoreAllMocks())

  it('shows the three administrative cards and the professor count', async () => {
    vi.mocked(getDashboardSummary).mockResolvedValue({ professor_count: 4 })
    renderDashboard()

    expect(
      screen.getByText('Gerenciamento de professores e boletins.'),
    ).toBeInTheDocument()
    expect(
      screen.getByRole('heading', { name: 'Gerenciar boletins' }),
    ).toBeInTheDocument()
    expect(
      screen.getByRole('heading', { name: 'Gerenciar professores' }),
    ).toBeInTheDocument()
    expect(
      screen.getByRole('heading', { name: 'Formulário de envio de boletins' }),
    ).toBeInTheDocument()
    await waitFor(() => expect(screen.getByText('4')).toBeInTheDocument())
    expect(
      screen.getByRole('link', { name: /Acessar boletins/ }),
    ).toHaveAttribute('href', '/report-cards')
    expect(
      screen.getByRole('link', { name: /Ver professores/ }),
    ).toHaveAttribute('href', '/professors')
    expect(
      screen.getByRole('link', { name: /Abrir formulário/ }),
    ).toHaveAttribute('href', '/send-report-card')
  })

  it('shows the initial-password notice with a direct link', () => {
    vi.mocked(getDashboardSummary).mockResolvedValue({ professor_count: 0 })
    renderDashboard({ ...admin, must_change_password: true })

    expect(
      screen.getByText(/Sua senha inicial ainda não foi alterada/),
    ).toBeInTheDocument()
    expect(
      screen.getByRole('link', { name: 'Trocar senha inicial' }),
    ).toHaveAttribute('href', '/set-password')
  })
})
