import { MemoryRouter } from 'react-router-dom'
import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import App from '@/App'
import { AuthContext } from '@/auth/AuthContext'
import type { User } from '@/auth/types'

vi.mock('@pages/dashboard/services', () => ({
  getDashboardSummary: vi.fn().mockResolvedValue({ professor_count: 2 }),
}))

const temporaryAdmin: User = {
  id: 5,
  username: 'admin',
  display_name: 'Admin Exemplo',
  role: 'administrator',
  must_change_password: true,
  is_active: true,
  phone_number: null,
  is_super_user: false,
}

function renderApp(path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AuthContext.Provider
        value={{
          user: temporaryAdmin,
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
    renderApp('/dashboard')

    expect(
      screen.getByRole('heading', { name: 'Olá, Admin Exemplo' }),
    ).toBeInTheDocument()
    expect(
      screen.getByText(/Sua senha inicial ainda não foi alterada/),
    ).toBeInTheDocument()
    expect(screen.getByLabelText('Conta de Administrador')).toBeInTheDocument()
  })

  it('keeps administrative pages behind the initial-password change', () => {
    renderApp('/professors')

    expect(
      screen.getByRole('heading', { name: 'Defina sua senha' }),
    ).toBeInTheDocument()
  })

  it('requires an initial-password change before opening the sending form', () => {
    renderApp('/send-report-card')

    expect(
      screen.getByRole('heading', { name: 'Defina sua senha' }),
    ).toBeInTheDocument()
  })
})
