import { api } from '@api/client'
import { formatBrazilPhone, nationalPhoneDigits } from '@utils/phoneUtils'
import type { Professor, ProfessorDraft, ProfessorUpdatePayload } from './types'

type AccountResponse = {
  id: number
  name: string | null
  username: string
  role: string
  phone_number: string | null
  is_deleted: boolean
}

export async function getProfessors(): Promise<Professor[]> {
  const { data } = await api.get<AccountResponse[]>(
    '/accounts/users?include_deleted=true',
  )
  return data
    .filter((account) => account.role === 'professor')
    .map((account) => ({
      id: account.id,
      username: account.username,
      display_name: account.name ?? '',
      whatsapp_number: formatBrazilPhone(account.phone_number ?? ''),
      is_active: !account.is_deleted,
    }))
}

export async function createProfessor(draft: ProfessorDraft): Promise<void> {
  const digits = nationalPhoneDigits(draft.whatsapp_number)
  await api.post('/accounts/users', {
    name: draft.display_name.trim(),
    username: draft.username.trim(),
    password: draft.password,
    role: 'professor',
    phone_number: digits ? `55${digits}` : null,
    course_ids: [],
  })
}

export async function updateProfessor(
  professorId: number,
  payload: ProfessorUpdatePayload,
): Promise<void> {
  if (payload.is_active) {
    await api.post(`/accounts/users/${professorId}/reactivate`)
  } else {
    await api.delete(`/accounts/users/${professorId}`)
  }
}

export async function resetProfessorPassword(
  professorId: number,
  password: string,
): Promise<void> {
  await api.patch(`/accounts/users/${professorId}`, { password })
}
