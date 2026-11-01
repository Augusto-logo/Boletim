import { afterEach, describe, expect, it, vi } from 'vitest'

import { api } from '@api/client'
import { getDashboardSummary } from '@pages/dashboard/services'

describe('dashboard services', () => {
  afterEach(() => vi.restoreAllMocks())

  it('loads the dashboard summary', async () => {
    const summary = { professor_count: 3 }
    const get = vi.spyOn(api, 'get').mockResolvedValue({ data: summary })

    await expect(getDashboardSummary()).resolves.toEqual(summary)
    expect(get).toHaveBeenCalledWith('/admin/dashboard')
  })

  it('converts request failures to an error message', async () => {
    vi.spyOn(api, 'get').mockRejectedValue(new Error('network down'))

    await expect(getDashboardSummary()).rejects.toThrow(
      'Não foi possível carregar o total de Professores.',
    )
  })
})
