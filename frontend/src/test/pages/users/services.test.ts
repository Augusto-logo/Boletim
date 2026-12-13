import { afterEach, describe, expect, it, vi } from 'vitest'

import { api } from '@api/client'
import {
  createUser,
  getUsers,
  permanentlyDeleteUser,
  resetUserPassword,
  updateUser,
  updateUserDetails,
} from '@pages/users/services'

describe('users services', () => {
  afterEach(() => vi.restoreAllMocks())

  it('loads active and inactive accounts without filtering by account type', async () => {
    const accounts = [
      {
        id: 1,
        username: 'admin',
        name: 'Superusuário',
        is_super_user: true,
        is_deleted: false,
      },
      {
        id: 2,
        username: 'servidor',
        name: 'Servidor',
        is_super_user: false,
        is_deleted: false,
      },
      {
        id: 3,
        username: 'inactive',
        name: null,
        is_super_user: false,
        is_deleted: true,
      },
    ]
    const get = vi.spyOn(api, 'get').mockResolvedValue({ data: accounts })

    await expect(getUsers()).resolves.toEqual([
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
      {
        id: 3,
        username: 'inactive',
        display_name: '',
        is_active: false,
        is_super_user: false,
      },
    ])
    expect(get).toHaveBeenCalledWith('/accounts/users?include_deleted=true')
  })

  it('creates a Usuário with the submitted draft only', async () => {
    const post = vi.spyOn(api, 'post').mockResolvedValue({ data: {} })

    await createUser({
      username: 'servidor',
      display_name: 'Servidor',
      password: 'temporary-password',
    })

    expect(post).toHaveBeenCalledWith('/accounts/users', {
      name: 'Servidor',
      username: 'servidor',
      password: 'temporary-password',
    })
  })

  it('updates account details without courses', async () => {
    const patch = vi.spyOn(api, 'patch').mockResolvedValue({ data: {} })

    await updateUserDetails(12, {
      display_name: 'Novo Nome',
      username: 'novo-usuario',
    })

    expect(patch).toHaveBeenCalledWith('/accounts/users/12', {
      name: 'Novo Nome',
      username: 'novo-usuario',
    })
  })

  it('deactivates and reactivates accounts through account endpoints', async () => {
    const remove = vi.spyOn(api, 'delete').mockResolvedValue({ data: {} })
    const post = vi.spyOn(api, 'post').mockResolvedValue({ data: {} })

    await updateUser(12, { is_active: false })
    await updateUser(12, { is_active: true })

    expect(remove).toHaveBeenCalledWith('/accounts/users/12')
    expect(post).toHaveBeenCalledWith('/accounts/users/12/reactivate')
  })

  it('permanently deletes an account', async () => {
    const remove = vi.spyOn(api, 'delete').mockResolvedValue({ data: {} })

    await permanentlyDeleteUser(12)

    expect(remove).toHaveBeenCalledWith('/accounts/users/12/permanent')
  })

  it('resets a user password', async () => {
    const patch = vi.spyOn(api, 'patch').mockResolvedValue({ data: {} })

    await resetUserPassword(12, 'temporary-password')

    expect(patch).toHaveBeenCalledWith('/accounts/users/12', {
      password: 'temporary-password',
    })
  })
})
