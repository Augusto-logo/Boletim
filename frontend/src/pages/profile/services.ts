import { api } from '@api/client'
import type {
  PasswordChangePayload,
  ProfileApiResponse,
  ProfileUpdatePayload,
} from './types'

export async function getProfile(): Promise<ProfileApiResponse> {
  const { data } = await api.get<ProfileApiResponse>('/accounts/profile/me')
  return data
}

export async function updateProfile(
  payload: ProfileUpdatePayload,
): Promise<ProfileApiResponse> {
  const { data } = await api.patch<ProfileApiResponse>(
    '/accounts/profile/me',
    payload,
  )
  return data
}

export async function changePassword(
  payload: PasswordChangePayload,
): Promise<void> {
  await api.post('/accounts/profile/change-password', payload)
}
