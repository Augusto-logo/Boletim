import axios from 'axios'

export type FieldError = { field: string; message: string }

export type ApiProblem = {
  type: string
  title: string
  status: number
  detail: string
  errors?: FieldError[]
}

export class UserFacingError extends Error {
  constructor(message: string, options?: { cause?: unknown }) {
    super(message, options)
    this.name = 'UserFacingError'
  }
}

export function apiProblem(error: unknown): ApiProblem | null {
  if (error instanceof UserFacingError && error.cause !== undefined) {
    return apiProblem(error.cause)
  }
  if (!axios.isAxiosError(error)) return null
  const data: unknown = error.response?.data
  if (!data || typeof data !== 'object') return null
  const candidate = data as Partial<ApiProblem>
  if (
    typeof candidate.title !== 'string' ||
    typeof candidate.detail !== 'string' ||
    typeof candidate.status !== 'number'
  ) {
    return null
  }
  return {
    type: typeof candidate.type === 'string' ? candidate.type : 'about:blank',
    title: candidate.title,
    status: candidate.status,
    detail: candidate.detail,
    errors: Array.isArray(candidate.errors)
      ? candidate.errors.filter(
          (item): item is FieldError =>
            typeof item === 'object' &&
            item !== null &&
            Boolean(item) &&
            typeof item.field === 'string' &&
            typeof item.message === 'string',
        )
      : undefined,
  }
}

export function errorMessage(error: unknown, fallback: string): string {
  const problem = apiProblem(error)
  if (problem) return problem.detail
  if (error instanceof UserFacingError) return error.message
  return fallback
}

export function reportCardOptionsErrorMessage(error: unknown): string {
  const problem = apiProblem(error)
  if (problem?.detail.toLocaleLowerCase().includes('período letivo atual')) {
    return 'Formulário indisponível até que um Administrador configure o período letivo corrente.'
  }
  return errorMessage(error, 'Não foi possível carregar as opções de boletim.')
}

export function fieldErrors(error: unknown): Record<string, string> {
  const errors = apiProblem(error)?.errors ?? []
  return Object.fromEntries(
    errors.map(({ field, message }) => [field, message]),
  )
}

export function isApiProblem(error: unknown): boolean {
  return apiProblem(error) !== null
}
