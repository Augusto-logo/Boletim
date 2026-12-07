import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import * as userServices from '@pages/users/services'
import { UsersPage } from '@pages/users/UsersPage'

describe('UsersPage', () => {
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
    vi.spyOn(userServices, 'getUsers').mockResolvedValue([
      {
        id: 1,
        username: 'admin',
        display_name: 'Superusuário',
        is_active: true,
        is_super_user: true,
      },
      {
        id: 2,
        username: 'servidor',
        display_name: 'Servidor',
        is_active: true,
        is_super_user: false,
      },
    ])
  })

  afterEach(() => vi.restoreAllMocks())

  it('lists the Superusuário without destructive actions', async () => {
    render(<UsersPage />)

    const superUserRow = (await screen.findByText('admin')).closest('tr')
    expect(superUserRow).not.toBeNull()
    const row = within(superUserRow as HTMLTableRowElement)
    expect(row.getByText('SUPERUSUÁRIO')).toBeInTheDocument()
    expect(
      row.queryByRole('button', { name: 'Excluir Usuário admin' }),
    ).not.toBeInTheDocument()
    expect(
      row.queryByRole('button', { name: 'Desativar' }),
    ).not.toBeInTheDocument()

    const userRow = screen.getByText('servidor').closest('tr')
    expect(userRow).not.toBeNull()
    expect(
      within(userRow as HTMLTableRowElement).getByRole('button', {
        name: 'Excluir Usuário servidor',
      }),
    ).toBeInTheDocument()
  })

  it('opens the registration modal and validates required fields', async () => {
    const user = userEvent.setup()
    render(<UsersPage />)

    await user.click(
      screen.getAllByRole('button', { name: 'Cadastrar Usuário' })[0],
    )
    const dialog = screen.getByRole('dialog', { name: 'Novo Usuário' })
    await user.click(
      within(dialog).getByRole('button', { name: 'Cadastrar Usuário' }),
    )

    expect(
      within(dialog).getByText('Informe o nome completo.'),
    ).toBeInTheDocument()
    expect(within(dialog).getByText('Informe o usuário.')).toBeInTheDocument()
    expect(
      within(dialog).getByText('Informe a senha temporária.'),
    ).toBeInTheDocument()
    expect(within(dialog).queryByLabelText(/WhatsApp/)).not.toBeInTheDocument()
  })

  it('creates a Usuário without role, courses or phone', async () => {
    const user = userEvent.setup()
    const create = vi
      .spyOn(userServices, 'createUser')
      .mockResolvedValue(undefined)
    render(<UsersPage />)

    await user.click(
      screen.getAllByRole('button', { name: 'Cadastrar Usuário' })[0],
    )
    const dialog = screen.getByRole('dialog', { name: 'Novo Usuário' })
    await user.type(
      within(dialog).getByLabelText('Nome completo'),
      'Usuária Exemplo',
    )
    await user.type(within(dialog).getByLabelText('Usuário'), 'usuaria')
    await user.type(within(dialog).getByLabelText('Senha temporária'), 'senha')
    await user.click(
      within(dialog).getByRole('button', { name: 'Cadastrar Usuário' }),
    )

    await waitFor(() =>
      expect(create).toHaveBeenCalledWith({
        display_name: 'Usuária Exemplo',
        username: 'usuaria',
        password: 'senha',
      }),
    )
    await waitFor(() => expect(dialog).not.toHaveAttribute('open'))
  })

  it('confirms permanent deletion without listing courses', async () => {
    const user = userEvent.setup()
    vi.spyOn(userServices, 'permanentlyDeleteUser').mockResolvedValue(undefined)
    render(<UsersPage />)

    const deleteButtons = await screen.findAllByRole('button', {
      name: 'Excluir Usuário servidor',
    })
    await user.click(deleteButtons[0])
    const dialog = screen.getByRole('dialog', {
      name: 'Excluir conta permanentemente?',
    })
    expect(
      within(dialog).queryByText(/Cursos atribuídos/),
    ).not.toBeInTheDocument()
    await user.click(
      within(dialog).getByRole('button', { name: 'Excluir conta' }),
    )

    await waitFor(() =>
      expect(userServices.permanentlyDeleteUser).toHaveBeenCalledWith(2),
    )
  })
})
