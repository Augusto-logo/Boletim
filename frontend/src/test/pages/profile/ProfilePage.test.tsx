import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { ProfilePage } from '@pages/profile/ProfilePage'
import { changePassword, getProfile } from '@pages/profile/services'

const { refresh } = vi.hoisted(() => ({ refresh: vi.fn() }))

vi.mock('@/auth/AuthContext', () => ({
  useAuth: () => ({ user: null, refresh }),
}))

vi.mock('@pages/profile/services', () => ({
  changePassword: vi.fn(),
  getProfile: vi.fn(),
  updateProfile: vi.fn(),
}))

describe('ProfilePage', () => {
  afterEach(cleanup)

  beforeEach(() => {
    vi.mocked(getProfile).mockReset()
    vi.mocked(changePassword).mockReset()
    refresh.mockReset()

    vi.mocked(getProfile).mockResolvedValue({
      name: 'Ada Lovelace',
      username: 'ada',
    })
    vi.mocked(changePassword).mockResolvedValue(undefined)
    refresh.mockResolvedValue(undefined)
  })

  function fillPasswordForm() {
    fireEvent.change(screen.getByLabelText(/senha atual/i), {
      target: { value: 'current-password' },
    })
    fireEvent.change(screen.getByLabelText('Nova senha *'), {
      target: { value: 'new-password-123' },
    })
    fireEvent.change(screen.getByLabelText(/confirme a nova senha/i), {
      target: { value: 'new-password-123' },
    })
  }

  it('does not offer a phone number on the profile', async () => {
    render(<ProfilePage />)

    await screen.findByDisplayValue('Ada Lovelace')
    expect(screen.queryByLabelText(/telefone/i)).toBeNull()
    expect(screen.queryByLabelText(/número do usuário/i)).toBeNull()
  })

  it('shows RFC 9457 field errors next to the matching password field', async () => {
    vi.mocked(changePassword).mockRejectedValue({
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
              field: 'current_password',
              message: 'Senha atual inválida.',
            },
          ],
        },
      },
    })
    render(<ProfilePage />)

    await screen.findByLabelText(/senha atual/i)
    fillPasswordForm()
    fireEvent.click(screen.getByRole('button', { name: /atualizar senha/i }))

    expect(await screen.findByText('Senha atual inválida.')).toBeInTheDocument()
    expect(changePassword).toHaveBeenCalledWith({
      current_password: 'current-password',
      new_password: 'new-password-123',
      confirmation: 'new-password-123',
    })
  })

  it('clears validation errors when the password change succeeds', async () => {
    render(<ProfilePage />)

    await screen.findByLabelText(/senha atual/i)
    fillPasswordForm()
    fireEvent.click(screen.getByRole('button', { name: /atualizar senha/i }))

    expect(
      await screen.findByText('Senha alterada com sucesso.'),
    ).toBeInTheDocument()
    await waitFor(() => {
      expect(screen.getByLabelText(/senha atual/i)).toHaveValue('')
      expect(screen.getByLabelText('Nova senha *')).toHaveValue('')
      expect(screen.getByLabelText(/confirme a nova senha/i)).toHaveValue('')
    })
    expect(screen.queryByText('Informe sua senha atual.')).toBeNull()
    expect(screen.queryByText('Informe a nova senha.')).toBeNull()
    expect(screen.queryByText('Confirme a nova senha.')).toBeNull()
    expect(
      screen.getByRole('button', { name: /atualizar senha/i }),
    ).toBeDisabled()
    expect(
      screen.getByRole('button', { name: /salvar alterações/i }),
    ).toBeDisabled()
  })
})
