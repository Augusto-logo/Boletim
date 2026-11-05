import { api } from '@api/client'
import { formatBrazilPhone, nationalPhoneDigits } from '@utils/phoneUtils'
import type {
  Professor,
  ProfessorCourse,
  ProfessorDraft,
  ProfessorEditPayload,
  ProfessorUpdatePayload,
} from './types'

type AccountResponse = {
  id: number
  name: string | null
  username: string
  role: string
  phone_number: string | null
  is_deleted: boolean
  course_ids: number[]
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
      course_ids: account.course_ids,
    }))
}

export async function getCourses(): Promise<ProfessorCourse[]> {
  const { data } = await api.get<ProfessorCourse[]>('/courses')
  return data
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

export async function updateProfessorDetails(
  professorId: number,
  payload: ProfessorEditPayload,
): Promise<void> {
  await api.patch(`/accounts/users/${professorId}`, {
    name: payload.display_name.trim(),
    username: payload.username.trim(),
    course_ids: payload.course_ids,
  })
}

export async function permanentlyDeleteProfessor(
  professorId: number,
): Promise<void> {
  await api.delete(`/accounts/users/${professorId}/permanent`)
}

export async function resetProfessorPassword(
  professorId: number,
  password: string,
): Promise<void> {
  await api.patch(`/accounts/users/${professorId}`, { password })
}
