import axios from 'axios'

export const api = axios.create({
  baseURL: '/api/v1',
  withCredentials: true,
  headers: { 'Content-Type': 'application/json' },
})

let csrfToken: string | null = null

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
    ...(['POST', 'PUT', 'PATCH'].includes(method) ? { body: config.data } : {}),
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
  if (
    ['post', 'put', 'patch', 'delete'].includes(
      config.method?.toLowerCase() ?? '',
    )
  ) {
    if (!csrfToken) {
      const response = await axios.get<{ csrfToken: string }>(
        '/api/v1/auth/csrf',
        { withCredentials: true },
      )
      csrfToken = response.data.csrfToken
    }
    config.headers.set('X-CSRFToken', csrfToken)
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
      if (error.response?.status === 401) csrfToken = null
    }
    return Promise.reject(error)
  },
)
