import { MemoryRouter } from 'react-router-dom'
import { render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'

import { AuthContext } from '@/auth/AuthContext'
import { ProfessorDashboardPage } from '@pages/dashboard/ProfessorDashboardPage'

describe('ProfessorDashboardPage', () => {
  it('shows only the report-card sending form card and the password notice', () => {
    render(
      <MemoryRouter>
        <AuthContext.Provider
          value={{
            user: {
              id: 3,
              username: 'teacher',
              display_name: 'Teacher Example',
              role: 'professor',
              must_change_password: true,
              is_active: true,
              phone_number: null,
              is_super_user: false,
            },
            loading: false,
            refresh: vi.fn(),
            login: vi.fn(),
            logout: vi.fn(),
          }}
        >
          <ProfessorDashboardPage />
        </AuthContext.Provider>
      </MemoryRouter>,
    )

    expect(
      screen.getByRole('heading', { name: 'Formulário de envio de boletins' }),
    ).toBeInTheDocument()
    expect(screen.getAllByRole('link')).toHaveLength(2)
    expect(
      screen.getByRole('link', { name: 'Formulário de envio de boletins' }),
    ).toHaveAttribute('href', '/send-report-card')
    expect(
      screen.getByRole('link', { name: 'Trocar senha inicial' }),
    ).toHaveAttribute('href', '/set-password')
  })
})
