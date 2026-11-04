import { afterEach, describe, expect, it, vi } from 'vitest'

import { api } from '@api/client'
import {
  getProfessors,
  updateProfessorStatus,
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

  it('normalizes the phone number and flips status when updating a professor', async () => {
    const put = vi.spyOn(api, 'put').mockResolvedValue({ data: {} })
    const professor: Professor = {
      id: 12,
      username: 'professor',
      display_name: 'Professora',
      whatsapp_number: '+5531999990000',
      is_active: true,
    }

    await updateProfessorStatus(professor)

    expect(put).toHaveBeenCalledWith('/admin/professors/12', {
      username: 'professor',
      display_name: 'Professora',
      whatsapp_number: '31999990000',
      is_active: false,
    })
  })

  it('converts API errors to useful messages', async () => {
    vi.spyOn(api, 'get').mockRejectedValue({
      isAxiosError: true,
      response: { data: { detail: 'Acesso negado.' } },
    })

    await expect(getProfessors()).rejects.toThrow('Acesso negado.')
  })
})
