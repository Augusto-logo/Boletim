import axios, { type AxiosAdapter } from 'axios'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { api } from '@api/client'

describe('development HTTP diagnostics', () => {
  let relay: ReturnType<typeof vi.spyOn>

  beforeEach(() => {
    relay = vi
      .spyOn(globalThis, 'fetch')
      .mockResolvedValue({ ok: true } as Response)
  })

  afterEach(() => {
    vi.restoreAllMocks()
    api.defaults.adapter = axios.defaults.adapter
  })

  it('logs GET response bodies with the API route', async () => {
    api.defaults.adapter = (async (config) => ({
      data: { professor_count: 3 },
      status: 200,
      statusText: 'OK',
      headers: {},
      config,
    })) as AxiosAdapter

    await api.get('/admin/dashboard')

    await vi.waitFor(() => {
      expect(relay).toHaveBeenCalledWith(
        '/__dev/http-log',
        expect.objectContaining({
          method: 'POST',
          body: JSON.stringify({
            type: 'request',
            method: 'GET',
            route: '/api/v1/admin/dashboard',
          }),
        }),
      )
      expect(relay).toHaveBeenCalledWith(
        '/__dev/http-log',
        expect.objectContaining({
          method: 'POST',
          body: JSON.stringify({
            type: 'response',
            method: 'GET',
            route: '/api/v1/admin/dashboard',
            status: 200,
            body: { professor_count: 3 },
          }),
        }),
      )
    })
  })

  it('logs POST request bodies with the API route', async () => {
    vi.spyOn(axios, 'get').mockResolvedValue({
      data: { csrfToken: 'test-token' },
    })
    api.defaults.adapter = (async (config) => ({
      data: { id: 12 },
      status: 201,
      statusText: 'Created',
      headers: {},
      config,
    })) as AxiosAdapter

    await api.post('/admin/professors', { username: 'teacher' })

    await vi.waitFor(() =>
      expect(relay).toHaveBeenCalledWith(
        '/__dev/http-log',
        expect.objectContaining({
          body: JSON.stringify({
            type: 'request',
            method: 'POST',
            route: '/api/v1/admin/professors',
            body: { username: 'teacher' },
          }),
        }),
      ),
    )
  })

  it('logs response bodies and status for failed requests', async () => {
    api.defaults.adapter = (async (config) => {
      throw Object.assign(new Error('Request failed'), {
        isAxiosError: true,
        config,
        response: {
          data: { detail: 'Forbidden' },
          status: 403,
          statusText: 'Forbidden',
          headers: {},
          config,
        },
      })
    }) as AxiosAdapter

    await expect(api.get('/admin/dashboard')).rejects.toThrow('Request failed')
    await vi.waitFor(() =>
      expect(relay).toHaveBeenCalledWith(
        '/__dev/http-log',
        expect.objectContaining({
          body: JSON.stringify({
            type: 'error',
            method: 'GET',
            route: '/api/v1/admin/dashboard',
            status: 403,
            body: { detail: 'Forbidden' },
          }),
        }),
      ),
    )
  })
})
