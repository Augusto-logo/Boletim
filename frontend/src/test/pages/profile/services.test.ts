import { afterEach, describe, expect, it, vi } from 'vitest'

import { api } from '@api/client'
import {
  changePassword,
  getProfile,
  updateProfile,
} from '@pages/profile/services'

describe('profile services', () => {
  afterEach(() => vi.restoreAllMocks())

  const apiProfile = {
    name: 'Admin',
    username: 'admin',
    phone_number: '+5533998605771',
  }

  it('loads the profile from the shared API client', async () => {
    const get = vi.spyOn(api, 'get').mockResolvedValue({ data: apiProfile })

    await expect(getProfile()).resolves.toEqual(apiProfile)
    expect(get).toHaveBeenCalledWith('/accounts/profile/me')
  })

  it('sends the prepared profile payload', async () => {
    const patch = vi.spyOn(api, 'patch').mockResolvedValue({ data: apiProfile })

    await expect(
      updateProfile({
        name: 'Admin',
        username: 'admin',
        phone_number: '5533998605771',
      }),
    ).resolves.toEqual(apiProfile)
    expect(patch).toHaveBeenCalledWith('/accounts/profile/me', {
      name: 'Admin',
      username: 'admin',
      phone_number: '5533998605771',
    })
  })

  it('submits password confirmation for backend validation', async () => {
    const post = vi.spyOn(api, 'post').mockResolvedValue({ data: {} })

    await changePassword({
      current_password: 'current',
      new_password: 'new-password',
      confirmation: 'new-password',
    })
    expect(post).toHaveBeenCalledWith('/accounts/profile/change-password', {
      current_password: 'current',
      new_password: 'new-password',
      confirmation: 'new-password',
    })
  })
})
