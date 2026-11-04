import { MemoryRouter } from 'react-router-dom'
import {
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { AuthProvider } from '@/auth/AuthContext'
import { LoginPage } from '@pages/login/LoginPage'

const login = vi.fn()
const navigate = vi.fn()

vi.mock('@/auth/AuthContext', () => ({
  useAuth: () => ({ login }),
  AuthProvider: ({ children }: { children: React.ReactNode }) => children,
}))
vi.mock('react-router-dom', async () => {
  const actual =
    await vi.importActual<typeof import('react-router-dom')>('react-router-dom')
  return { ...actual, useNavigate: () => navigate }
})

describe('LoginPage', () => {
  const renderPage = () =>
    render(
      <MemoryRouter>
        <AuthProvider>
          <LoginPage />
        </AuthProvider>
      </MemoryRouter>,
    )

  beforeEach(() => {
    login.mockReset()
    navigate.mockReset()
  })

  it('sends credentials and navigates to the dashboard', async () => {
    login.mockResolvedValue({ must_change_password: false })
    const { container } = renderPage()
    const fields = within(container)
    fireEvent.change(fields.getByLabelText('Usuário'), {
      target: { value: 'admin' },
    })
    fireEvent.change(fields.getByLabelText('Senha'), {
      target: { value: 'secret' },
    })
    fireEvent.click(fields.getByRole('button', { name: /entrar/i }))
    await waitFor(() =>
      expect(login).toHaveBeenCalledWith('admin', 'secret', false),
    )
    expect(navigate).toHaveBeenCalledWith('/dashboard')
  })

  it('requires the initial password before entering the application', async () => {
    login.mockResolvedValue({ must_change_password: true })
    const { container } = renderPage()
    const fields = within(container)
    fireEvent.change(fields.getByLabelText('Usuário'), {
      target: { value: 'admin' },
    })
    fireEvent.change(fields.getByLabelText('Senha'), {
      target: { value: 'temporary' },
    })
    fireEvent.click(fields.getByRole('button', { name: /entrar/i }))

    await waitFor(() => expect(navigate).toHaveBeenCalledWith('/set-password'))
  })

  it('supports session duration and password visibility controls', async () => {
    login.mockResolvedValue({ must_change_password: false })
    const { container } = renderPage()
    const fields = within(container)
    fireEvent.change(fields.getByLabelText('Usuário'), {
      target: { value: 'admin' },
    })
    fireEvent.change(fields.getByLabelText('Senha'), {
      target: { value: 'secret' },
    })
    fireEvent.click(fields.getByRole('button', { name: 'Mostrar senha' }))
    expect(fields.getByLabelText('Senha')).toHaveAttribute('type', 'text')
    fireEvent.click(fields.getByLabelText('Manter sessão por 1 dia'))
    fireEvent.click(fields.getByRole('button', { name: /entrar/i }))
    await waitFor(() =>
      expect(login).toHaveBeenCalledWith('admin', 'secret', true),
    )
  })

  it('sends an unremembered session by default', async () => {
    login.mockResolvedValue({ must_change_password: false })
    const { container } = renderPage()
    const fields = within(container)
    fireEvent.change(fields.getByLabelText('Usuário'), {
      target: { value: 'admin' },
    })
    fireEvent.change(fields.getByLabelText('Senha'), {
      target: { value: 'secret' },
    })
    fireEvent.click(fields.getByRole('button', { name: /entrar/i }))
    await waitFor(() =>
      expect(login).toHaveBeenCalledWith('admin', 'secret', false),
    )
  })

  it('shows a useful message after rejected login', async () => {
    login.mockRejectedValue(
      new Error('Não foi possível entrar. Verifique seus dados.'),
    )
    const { container } = renderPage()
    const fields = within(container)
    fireEvent.change(fields.getByLabelText('Usuário'), {
      target: { value: 'admin' },
    })
    fireEvent.change(fields.getByLabelText('Senha'), {
      target: { value: 'wrong' },
    })
    fireEvent.click(fields.getByRole('button', { name: /entrar/i }))
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Não foi possível entrar',
    )
  })
})
