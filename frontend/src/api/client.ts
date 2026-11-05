import axios from 'axios'

export const api = axios.create({
  baseURL: '/api/v1',
  withCredentials: true,
  headers: { 'Content-Type': 'application/json' },
})

export const AUTH_SESSION_EXPIRED_EVENT = 'boletim:auth-session-expired'

let accessToken: string | null = null
let refreshRequest: Promise<string | null> | null = null

export function setAccessToken(token: string | null) {
  accessToken = token
}

async function refreshAccessToken(): Promise<string | null> {
  if (!refreshRequest) {
    refreshRequest = axios
      .post<{ access_token: string }>('/api/v1/auth/refresh', undefined, {
        withCredentials: true,
      })
      .then(({ data }) => {
        accessToken = data.access_token
        return accessToken
      })
      .catch((error: unknown) => {
        accessToken = null
        if (axios.isAxiosError(error) && error.response?.status === 401) {
          return null
        }
        throw error
      })
      .finally(() => {
        refreshRequest = null
      })
  }
  return refreshRequest
}

function requestRoute(config: { baseURL?: string; url?: string }) {
  const base = config.baseURL ?? '/api/v1'
  const path = config.url ?? ''
  if (/^https?:\/\//i.test(path)) {
    const url = new URL(path)
    const apiPath =
      url.pathname === '/api/v1' || url.pathname.startsWith('/api/v1/')
        ? url.pathname
        : `/api/v1${url.pathname.startsWith('/') ? '' : '/'}${url.pathname}`
    return `${apiPath}${url.search}`
  }
  const [pathname, query] = path.split(/(?=\?)/, 2)
  const route = `${base.replace(/\/$/, '')}/${pathname.replace(/^\//, '')}`
  return `${route.replace(/\/{2,}/g, '/')}${query ?? ''}`
}

function relayDevelopmentLog(entry: Record<string, unknown>) {
  if (!import.meta.env.DEV) return
  void fetch('/__dev/http-log', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(entry),
  }).catch(() => {
    // A indisponibilidade do relay não deve interferir na chamada à API.
  })
}

function logDevelopmentRequest(config: {
  baseURL?: string
  url?: string
  method?: string
  data?: unknown
}) {
  const method = config.method?.toUpperCase() ?? 'GET'
  relayDevelopmentLog({
    type: 'request',
    method,
    route: requestRoute(config),
    ...(['POST', 'PUT', 'PATCH'].includes(method) &&
    !config.url?.startsWith('/auth/token')
      ? { body: config.data }
      : {}),
  })
}

function logDevelopmentResponse(
  config: { baseURL?: string; url?: string; method?: string },
  status: number,
  body: unknown,
  kind: 'response' | 'error',
) {
  relayDevelopmentLog({
    type: kind,
    method: config.method?.toUpperCase() ?? 'GET',
    route: requestRoute(config),
    status,
    body,
  })
}

api.interceptors.request.use(async (config) => {
  logDevelopmentRequest(config)
  if (accessToken && !config.url?.startsWith('/auth/token')) {
    config.headers.set('Authorization', `Bearer ${accessToken}`)
  }
  return config
})

api.interceptors.response.use(
  (response) => {
    if (response.config.method?.toLowerCase() === 'get') {
      logDevelopmentResponse(
        response.config,
        response.status,
        response.data,
        'response',
      )
    }
    return response
  },
  (error: unknown) => {
    if (axios.isAxiosError(error)) {
      const originalRequest = error.config
      if (
        error.response?.status === 401 &&
        originalRequest &&
        !originalRequest.headers['x-auth-retried'] &&
        !originalRequest.url?.startsWith('/auth/token') &&
        originalRequest.url !== '/auth/refresh' &&
        originalRequest.url !== '/auth/logout'
      ) {
        originalRequest.headers['x-auth-retried'] = 'true'
        return refreshAccessToken().then((token) => {
          if (token) {
            originalRequest.headers.Authorization = `Bearer ${token}`
            return api(originalRequest)
          }
          accessToken = null
          window.dispatchEvent(new Event(AUTH_SESSION_EXPIRED_EVENT))
          return Promise.reject(error)
        })
      }
      if (error.response) {
        logDevelopmentResponse(
          error.config ?? {},
          error.response.status,
          error.response.data,
          'error',
        )
      } else {
        relayDevelopmentLog({
          type: 'error',
          method: error.config?.method?.toUpperCase() ?? 'GET',
          route: requestRoute(error.config ?? {}),
          message: error.message,
        })
      }
    }
    return Promise.reject(error)
  },
)
