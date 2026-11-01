import { afterEach, describe, expect, it, vi } from 'vitest'

import { changePassword, getCurrentUser, login, logout } from '@/auth/services'
import { api } from '@api/client'

describe('authentication services', () => {
  afterEach(() => vi.restoreAllMocks())

  it('uses the shared API client for session, login, logout, and password change', async () => {
    const user = {
      id: 1,
      username: 'admin',
      display_name: 'Admin',
      role: 'administrator' as const,
      must_change_password: false,
      is_active: true,
    }
    const get = vi.spyOn(api, 'get').mockResolvedValue({ data: user })
    const post = vi.spyOn(api, 'post').mockResolvedValue({ data: user })

    await expect(getCurrentUser()).resolves.toEqual(user)
    await expect(login('admin', 'secret')).resolves.toEqual(user)
    await expect(logout()).resolves.toBeUndefined()
    await expect(changePassword('new-password')).resolves.toBeUndefined()

    expect(get).toHaveBeenCalledWith('/auth/me')
    expect(post).toHaveBeenNthCalledWith(1, '/auth/login', {
      username: 'admin',
      password: 'secret',
    })
    expect(post).toHaveBeenNthCalledWith(2, '/auth/logout')
    expect(post).toHaveBeenNthCalledWith(3, '/auth/password', {
      new_password: 'new-password',
    })
  })

  it('converts API details to an Error message', async () => {
    vi.spyOn(api, 'post').mockRejectedValue({
      isAxiosError: true,
      response: { data: { detail: 'Credenciais inválidas.' } },
    })

    await expect(login('admin', 'wrong')).rejects.toThrow(
      'Credenciais inválidas.',
    )
  })
})
