import { afterEach, describe, expect, it, vi } from 'vitest'

import { api } from '@api/client'
import { getProfile, updateProfile } from '@pages/profile/services'

describe('profile services', () => {
  afterEach(() => vi.restoreAllMocks())

  it('loads and updates the administrator profile through the shared API client', async () => {
    const profile = { display_name: 'Admin', whatsapp_number: '+5531999990000' }
    const get = vi.spyOn(api, 'get').mockResolvedValue({ data: profile })
    const put = vi.spyOn(api, 'put').mockResolvedValue({ data: profile })

    await expect(getProfile()).resolves.toEqual(profile)
    await expect(updateProfile(profile)).resolves.toEqual(profile)
    expect(get).toHaveBeenCalledWith('/auth/profile')
    expect(put).toHaveBeenCalledWith('/auth/profile', profile)
  })

  it('provides a useful fallback when the API request fails', async () => {
    vi.spyOn(api, 'get').mockRejectedValue(new Error('network down'))

    await expect(getProfile()).rejects.toThrow(
      'Não foi possível carregar o perfil.',
    )
  })
})
