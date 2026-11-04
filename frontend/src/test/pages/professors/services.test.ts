import { afterEach, describe, expect, it, vi } from 'vitest'

import { api } from '@api/client'
import {
  createProfessor,
  getProfessors,
  resetProfessorPassword,
  updateProfessor,
} from '@pages/professors/services'
import type { Professor } from '@pages/professors/types'

describe('professors services', () => {
  afterEach(() => vi.restoreAllMocks())

  it('loads professors from the shared API client', async () => {
    const professors: Professor[] = [
      {
        id: 1,
        username: 'professor',
        display_name: 'Professora',
        whatsapp_number: '+5531999990000',
        is_active: true,
      },
    ]
    const get = vi.spyOn(api, 'get').mockResolvedValue({ data: professors })

    await expect(getProfessors()).resolves.toEqual(professors)
    expect(get).toHaveBeenCalledWith('/admin/professors')
  })

  it('creates a professor with the submitted draft', async () => {
    const post = vi.spyOn(api, 'post').mockResolvedValue({ data: {} })
    const draft = {
      username: 'professor',
      display_name: 'Professora',
      whatsapp_number: '31999990000',
      password: 'temporary-password',
    }

    await createProfessor(draft)

    expect(post).toHaveBeenCalledWith('/admin/professors', draft)
  })

  it('updates a professor with the prepared payload', async () => {
    const put = vi.spyOn(api, 'put').mockResolvedValue({ data: {} })

    await updateProfessor(12, {
      username: 'professor',
      display_name: 'Professora',
      whatsapp_number: '31999990000',
      is_active: false,
    })

    expect(put).toHaveBeenCalledWith('/admin/professors/12', {
      username: 'professor',
      display_name: 'Professora',
      whatsapp_number: '31999990000',
      is_active: false,
    })
  })

  it('resets a professor password', async () => {
    const post = vi.spyOn(api, 'post').mockResolvedValue({ data: {} })

    await resetProfessorPassword(12, 'temporary-password')

    expect(post).toHaveBeenCalledWith('/admin/professors/12/password', {
      password: 'temporary-password',
    })
  })
})
