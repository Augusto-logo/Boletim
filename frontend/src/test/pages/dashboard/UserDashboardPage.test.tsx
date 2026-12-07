import { MemoryRouter } from 'react-router-dom'
import { render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'

import { AuthContext } from '@/auth/AuthContext'
import { UserDashboardPage } from '@pages/dashboard/UserDashboardPage'

describe('UserDashboardPage', () => {
  it('shows only the report-card sending form card and the password notice', () => {
    render(
      <MemoryRouter>
        <AuthContext.Provider
          value={{
            user: {
              id: 3,
              username: 'servidor',
              display_name: 'Usuário Exemplo',
              must_change_password: true,
              is_active: true,
              is_super_user: false,
            },
            loading: false,
            refresh: vi.fn(),
            login: vi.fn(),
            logout: vi.fn(),
          }}
        >
          <UserDashboardPage />
        </AuthContext.Provider>
      </MemoryRouter>,
    )

    expect(
      screen.getByRole('heading', { name: 'Formulário de envio de boletins' }),
    ).toBeInTheDocument()
    expect(screen.getAllByRole('link')).toHaveLength(2)
    expect(
      screen.getByRole('link', { name: /Abrir formulário/ }),
    ).toHaveAttribute('href', '/enviar-boletins')
    expect(
      screen.getByRole('link', { name: 'Trocar senha inicial' }),
    ).toHaveAttribute('href', '/definir-senha')
  })
})
