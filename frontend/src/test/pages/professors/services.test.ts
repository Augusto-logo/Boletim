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

  it('loads active and inactive professors from generic accounts', async () => {
    const accounts = [
      {
        id: 1,
        username: 'professor',
        name: 'Professora',
        role: 'professor',
        phone_number: '+5531999990000',
        is_deleted: false,
        course_ids: [2],
      },
      {
        id: 2,
        username: 'inactive',
        name: null,
        role: 'professor',
        phone_number: null,
        is_deleted: true,
        course_ids: [],
      },
      {
        id: 3,
        username: 'admin',
        name: 'Administrador',
        role: 'administrator',
        phone_number: null,
        is_deleted: false,
        course_ids: [],
      },
    ]
    const get = vi.spyOn(api, 'get').mockResolvedValue({ data: accounts })

    await expect(getProfessors()).resolves.toEqual([
      {
        id: 1,
        username: 'professor',
        display_name: 'Professora',
        whatsapp_number: '(31) 9 9999-0000',
        is_active: true,
        course_ids: [2],
      },
      {
        id: 2,
        username: 'inactive',
        display_name: '',
        whatsapp_number: '',
        is_active: false,
        course_ids: [],
      },
    ] satisfies Professor[])
    expect(get).toHaveBeenCalledWith('/accounts/users?include_deleted=true')
  })

  it('creates a professor with the submitted draft', async () => {
    const post = vi.spyOn(api, 'post').mockResolvedValue({ data: {} })
    const draft = {
      username: 'professor',
      display_name: 'Professora',
      whatsapp_number: '(31) 9 9999-0000',
      password: 'temporary-password',
    }

    await createProfessor(draft)

    expect(post).toHaveBeenCalledWith('/accounts/users', {
      name: 'Professora',
      username: 'professor',
      password: 'temporary-password',
      role: 'professor',
      phone_number: '5531999990000',
      course_ids: [],
    })
  })

  it('deactivates and reactivates professors through account endpoints', async () => {
    const remove = vi.spyOn(api, 'delete').mockResolvedValue({ data: {} })
    const post = vi.spyOn(api, 'post').mockResolvedValue({ data: {} })

    await updateProfessor(12, { is_active: false })
    await updateProfessor(12, { is_active: true })

    expect(remove).toHaveBeenCalledWith('/accounts/users/12')
    expect(post).toHaveBeenCalledWith('/accounts/users/12/reactivate')
  })

  it('resets a professor password', async () => {
    const patch = vi.spyOn(api, 'patch').mockResolvedValue({ data: {} })

    await resetProfessorPassword(12, 'temporary-password')

    expect(patch).toHaveBeenCalledWith('/accounts/users/12', {
      password: 'temporary-password',
    })
  })
})
