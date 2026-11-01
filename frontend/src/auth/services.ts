import type { User } from '@/auth/types'
import { api } from '@api/client'
import { errorMessage } from '@utils/errors'

async function withErrorMessage<T>(
  request: () => Promise<T>,
  fallback: string,
): Promise<T> {
  try {
    return await request()
  } catch (error) {
    throw new Error(errorMessage(error, fallback))
  }
}

export async function getCurrentUser(): Promise<User> {
  return withErrorMessage(async () => {
    const { data } = await api.get<User>('/auth/me')
    return data
  }, 'Não foi possível verificar a sessão.')
}

export async function login(username: string, password: string): Promise<User> {
  return withErrorMessage(async () => {
    const { data } = await api.post<User>('/auth/login', { username, password })
    return data
  }, 'Não foi possível entrar. Verifique seus dados.')
}

export async function logout(): Promise<void> {
  await withErrorMessage(
    () => api.post('/auth/logout').then(() => undefined),
    'Não foi possível encerrar a sessão.',
  )
}

export async function changePassword(newPassword: string): Promise<void> {
  await withErrorMessage(
    () =>
      api
        .post('/auth/password', { new_password: newPassword })
        .then(() => undefined),
    'Não foi possível alterar a senha.',
  )
}
