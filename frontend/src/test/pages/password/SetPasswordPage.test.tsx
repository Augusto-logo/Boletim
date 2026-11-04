import { MemoryRouter } from 'react-router-dom'
import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { SetPasswordPage } from '@pages/password/SetPasswordPage'
import { UserFacingError } from '@utils/errors'

const { refresh, navigate, setInitialPassword } = vi.hoisted(() => ({
  refresh: vi.fn(),
  navigate: vi.fn(),
  setInitialPassword: vi.fn(),
}))

vi.mock('@/auth/AuthContext', () => ({
  useAuth: () => ({ refresh }),
}))
vi.mock('@/auth/services', () => ({ setInitialPassword }))
vi.mock('react-router-dom', async () => {
  const actual =
    await vi.importActual<typeof import('react-router-dom')>('react-router-dom')
  return { ...actual, useNavigate: () => navigate }
})

describe('SetPasswordPage', () => {
  afterEach(cleanup)

  beforeEach(() => {
    refresh.mockReset()
    navigate.mockReset()
    vi.mocked(setInitialPassword).mockReset()
  })

  function renderPage() {
    return render(
      <MemoryRouter>
        <SetPasswordPage />
      </MemoryRouter>,
    )
  }

  it('sends simple required fields and the confirmation to the API', async () => {
    vi.mocked(setInitialPassword).mockResolvedValue(undefined)
    refresh.mockResolvedValue(undefined)
    renderPage()

    fireEvent.change(screen.getByLabelText('Nova senha'), {
      target: { value: 'short' },
    })
    fireEvent.change(screen.getByLabelText('Confirme a nova senha'), {
      target: { value: 'short' },
    })
    fireEvent.click(screen.getByRole('button', { name: /salvar senha/i }))

    await waitFor(() =>
      expect(setInitialPassword).toHaveBeenCalledWith('short', 'short'),
    )
  })

  it('shows backend field errors next to the matching field', async () => {
    vi.mocked(setInitialPassword).mockRejectedValue(
      new UserFacingError('Revise os campos informados.', {
        cause: {
          isAxiosError: true,
          response: {
            status: 422,
            data: {
              type: 'about:blank',
              title: 'Dados inválidos',
              status: 422,
              detail: 'Revise os campos informados.',
              errors: [
                {
                  field: 'confirmation',
                  message: 'A confirmação da senha não corresponde.',
                },
              ],
            },
          },
        },
      }),
    )
    renderPage()

    fireEvent.change(screen.getByLabelText('Nova senha'), {
      target: { value: 'new-password' },
    })
    fireEvent.change(screen.getByLabelText('Confirme a nova senha'), {
      target: { value: 'new-password' },
    })
    fireEvent.click(screen.getByRole('button', { name: /salvar senha/i }))

    expect(
      await screen.findByText('A confirmação da senha não corresponde.'),
    ).toBeInTheDocument()
  })

  it('requires both password fields before submitting', async () => {
    renderPage()

    fireEvent.click(screen.getByRole('button', { name: /salvar senha/i }))

    expect(screen.getByText('Informe a nova senha.')).toBeInTheDocument()
    expect(screen.getByText('Confirme a nova senha.')).toBeInTheDocument()
    expect(setInitialPassword).not.toHaveBeenCalled()
  })
})
