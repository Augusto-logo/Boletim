import { afterEach, describe, expect, it, vi } from 'vitest'

import {
  getCurrentUser,
  login,
  logout,
  setInitialPassword,
} from '@/auth/services'
import { api } from '@api/client'

describe('authentication services', () => {
  afterEach(() => vi.restoreAllMocks())

  it('uses the shared API client for session, login, logout, and password change', async () => {
    const user = {
      id: 1,
      username: 'admin',
      name: 'Admin',
      role: 'administrator' as const,
      phone_number: null,
      is_super_user: true,
      is_deleted: false,
      must_change_password: true,
      course_ids: [],
    }
    const get = vi.spyOn(api, 'get').mockResolvedValue({ data: user })
    const post = vi
      .spyOn(api, 'post')
      .mockResolvedValueOnce({ data: { access_token: 'first-token' } })
      .mockResolvedValueOnce({ data: { access_token: 'second-token' } })
      .mockResolvedValueOnce({ data: undefined })
      .mockResolvedValueOnce({ data: undefined })
    vi.spyOn(api, 'patch').mockResolvedValue({ data: undefined })

    await expect(getCurrentUser()).resolves.toMatchObject({
      ...user,
      display_name: 'Admin',
      must_change_password: true,
      is_active: true,
    })
    await expect(login('admin', 'secret', true)).resolves.toMatchObject({
      ...user,
      display_name: 'Admin',
    })
    await expect(logout()).resolves.toBeUndefined()
    await expect(
      setInitialPassword('new-password', 'new-password'),
    ).resolves.toBeUndefined()

    expect(post).toHaveBeenNthCalledWith(1, '/auth/refresh')
    expect(get).toHaveBeenNthCalledWith(1, '/accounts/profile/me')
    expect(post).toHaveBeenNthCalledWith(
      2,
      '/auth/token?remember_me=true',
      expect.any(URLSearchParams),
      expect.any(Object),
    )
    expect(get).toHaveBeenNthCalledWith(2, '/accounts/profile/me')
    expect(post).toHaveBeenNthCalledWith(3, '/auth/logout')
    expect(post).toHaveBeenNthCalledWith(4, '/accounts/profile/set-password', {
      password: 'new-password',
      confirmation: 'new-password',
    })
  })

  it('converts API details to an Error message', async () => {
    vi.spyOn(api, 'post').mockRejectedValue({
      isAxiosError: true,
      response: {
        data: {
          type: 'about:blank',
          title: 'Não autenticado',
          status: 401,
          detail: 'Credenciais inválidas.',
        },
      },
    })

    await expect(login('admin', 'wrong', false)).rejects.toThrow(
      'Credenciais inválidas.',
    )
  })
})
