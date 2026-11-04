import { mapApiUserToUser, withErrorMessage } from '@/auth/helpers'
import type { ApiUser, TokenResponse, User } from '@/auth/types'
import { api, setAccessToken } from '@api/client'

export async function getCurrentUser(): Promise<User> {
  return withErrorMessage(async () => {
    const { data: token } = await api.post<TokenResponse>('/auth/refresh')
    setAccessToken(token.access_token)
    const { data } = await api.get<ApiUser>('/accounts/profile/me')
    return mapApiUserToUser(data)
  }, 'Não foi possível verificar a sessão.')
}

export async function login(
  username: string,
  password: string,
  rememberMe: boolean,
): Promise<User> {
  return withErrorMessage(async () => {
    const form = new URLSearchParams({ username, password })
    const { data: token } = await api.post<TokenResponse>(
      `/auth/token?remember_me=${rememberMe}`,
      form,
      { headers: { 'Content-Type': 'application/x-www-form-urlencoded' } },
    )
    setAccessToken(token.access_token)
    const { data } = await api.get<ApiUser>('/accounts/profile/me')
    return mapApiUserToUser(data)
  }, 'Não foi possível entrar. Verifique seus dados.')
}

export async function logout(): Promise<void> {
  try {
    await withErrorMessage(
      () => api.post('/auth/logout').then(() => undefined),
      'Não foi possível encerrar a sessão.',
    )
  } finally {
    setAccessToken(null)
  }
}

export async function setInitialPassword(
  newPassword: string,
  confirmation: string,
): Promise<void> {
  await withErrorMessage(
    () =>
      api
        .post('/accounts/profile/set-password', {
          password: newPassword,
          confirmation,
        })
        .then(() => undefined),
    'Não foi possível definir a senha.',
  )
}
