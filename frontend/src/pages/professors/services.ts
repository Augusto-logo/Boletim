import { api } from '@api/client'
import type { Professor, ProfessorDraft, ProfessorUpdatePayload } from './types'

export async function getProfessors(): Promise<Professor[]> {
  const { data } = await api.get<Professor[]>('/admin/professors')
  return data
}

export async function createProfessor(draft: ProfessorDraft): Promise<void> {
  await api.post('/admin/professors', draft)
}

export async function updateProfessor(
  professorId: number,
  payload: ProfessorUpdatePayload,
): Promise<void> {
  await api.put(`/admin/professors/${professorId}`, payload)
}

export async function resetProfessorPassword(
  professorId: number,
  password: string,
): Promise<void> {
  await api.post(`/admin/professors/${professorId}/password`, { password })
}
