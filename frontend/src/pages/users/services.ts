import { api } from '@api/client'
import type {
  UserAccount,
  UserDraft,
  UserEditPayload,
  UserUpdatePayload,
} from './types'

type AccountResponse = {
  id: number
  name: string | null
  username: string
  is_super_user: boolean
  is_deleted: boolean
}

export async function getUsers(): Promise<UserAccount[]> {
  const { data } = await api.get<AccountResponse[]>(
    '/accounts/users?include_deleted=true',
  )
  return data.map((account) => ({
    id: account.id,
    username: account.username,
    display_name: account.name ?? '',
    is_active: !account.is_deleted,
    is_super_user: account.is_super_user,
  }))
}

export async function createUser(draft: UserDraft): Promise<void> {
  await api.post('/accounts/users', {
    name: draft.display_name.trim(),
    username: draft.username.trim(),
    password: draft.password,
  })
}

export async function updateUser(
  userId: number,
  payload: UserUpdatePayload,
): Promise<void> {
  if (payload.is_active) {
    await api.post(`/accounts/users/${userId}/reactivate`)
  } else {
    await api.delete(`/accounts/users/${userId}`)
  }
}

export async function updateUserDetails(
  userId: number,
  payload: UserEditPayload,
): Promise<void> {
  await api.patch(`/accounts/users/${userId}`, {
    name: payload.display_name.trim(),
    username: payload.username.trim(),
  })
}

export async function permanentlyDeleteUser(userId: number): Promise<void> {
  await api.delete(`/accounts/users/${userId}/permanent`)
}

export async function resetUserPassword(
  userId: number,
  password: string,
): Promise<void> {
  await api.patch(`/accounts/users/${userId}`, { password })
}
