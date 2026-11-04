import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { ProfessorsPage } from '@pages/professors/ProfessorsPage'
import * as professorServices from '@pages/professors/services'

describe('ProfessorsPage', () => {
  beforeEach(() => {
    Object.defineProperty(HTMLDialogElement.prototype, 'showModal', {
      configurable: true,
      value(this: HTMLDialogElement) {
        this.setAttribute('open', '')
      },
    })
    Object.defineProperty(HTMLDialogElement.prototype, 'close', {
      configurable: true,
      value(this: HTMLDialogElement) {
        this.removeAttribute('open')
      },
    })
    vi.spyOn(professorServices, 'getProfessors').mockResolvedValue([])
  })

  afterEach(() => vi.restoreAllMocks())

  it('opens the registration modal and treats WhatsApp as optional', async () => {
    const user = userEvent.setup()
    render(<ProfessorsPage />)

    await user.click(
      screen.getAllByRole('button', { name: 'Cadastrar Professor' })[0],
    )
    const dialog = screen.getByRole('dialog', { name: 'Novo Professor' })
    await user.click(
      within(dialog).getByRole('button', { name: 'Cadastrar Professor' }),
    )

    expect(
      within(dialog).getByText('Informe o nome completo.'),
    ).toBeInTheDocument()
    expect(within(dialog).getByText('Informe o usuário.')).toBeInTheDocument()
    expect(
      within(dialog).getByText('Informe a senha temporária.'),
    ).toBeInTheDocument()
    expect(
      within(dialog).queryByText('Informe o WhatsApp.'),
    ).not.toBeInTheDocument()
  })

  it('creates a professor without a phone number', async () => {
    const user = userEvent.setup()
    const create = vi
      .spyOn(professorServices, 'createProfessor')
      .mockResolvedValue(undefined)
    render(<ProfessorsPage />)

    await user.click(
      screen.getAllByRole('button', { name: 'Cadastrar Professor' })[0],
    )
    const dialog = screen.getByRole('dialog', { name: 'Novo Professor' })
    await user.type(
      within(dialog).getByLabelText('Nome completo'),
      'Professora Exemplo',
    )
    await user.type(within(dialog).getByLabelText('Usuário'), 'professora')
    await user.type(within(dialog).getByLabelText('Senha temporária'), 'senha')
    await user.click(
      within(dialog).getByRole('button', { name: 'Cadastrar Professor' }),
    )

    await waitFor(() =>
      expect(create).toHaveBeenCalledWith({
        display_name: 'Professora Exemplo',
        username: 'professora',
        whatsapp_number: '',
        password: 'senha',
      }),
    )
    await waitFor(() => expect(dialog).not.toHaveAttribute('open'))
  })
})
