import { afterEach, describe, expect, it, vi } from 'vitest'

import { api } from '@api/client'
import { getAuditEvents, getAuditOptions } from '@pages/audit/services'

describe('audit services', () => {
  afterEach(() => vi.restoreAllMocks())

  it('loads a page with only the filled filters', async () => {
    const page = {
      items: [],
      page: 2,
      page_size: 25,
      total: 0,
      pages: 0,
    }
    const get = vi.spyOn(api, 'get').mockResolvedValue({ data: page })

    await expect(
      getAuditEvents({
        page: 2,
        pageSize: 25,
        actor: ' Admin ',
        action: '',
        result: 'success',
        targetType: '',
        dateFrom: '2026-03-10',
        dateTo: '',
        q: '  100% ',
      }),
    ).resolves.toEqual(page)
    expect(get).toHaveBeenCalledWith('/audit-events', {
      params: {
        page: 2,
        page_size: 25,
        actor: 'Admin',
        result: 'success',
        date_from: '2026-03-10',
        q: '100%',
      },
    })
  })

  it('loads the closed filter options', async () => {
    const options = {
      actions: [{ value: 'account.create', label: 'Criação de conta' }],
      results: [{ value: 'success', label: 'Sucesso' }],
      target_types: [{ value: 'user', label: 'Usuário' }],
    }
    const get = vi.spyOn(api, 'get').mockResolvedValue({ data: options })

    await expect(getAuditOptions()).resolves.toEqual(options)
    expect(get).toHaveBeenCalledWith('/audit-events/options')
  })
})
