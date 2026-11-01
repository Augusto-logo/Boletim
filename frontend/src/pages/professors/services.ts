import { api } from '@api/client'
import { errorMessage } from '@utils/errors'

export type Professor = {
  id: number
  username: string
  display_name: string
  whatsapp_number: string
  is_active: boolean
}

export type ProfessorDraft = {
  username: string
  display_name: string
  whatsapp_number: string
  password: string
}

function requestError(error: unknown, fallback: string): Error {
  return new Error(errorMessage(error, fallback))
}

export async function getProfessors(): Promise<Professor[]> {
  try {
    const { data } = await api.get<Professor[]>('/admin/professors')
    return data
  } catch (error) {
    throw requestError(error, 'Não foi possível carregar Professores.')
  }
}

export async function createProfessor(draft: ProfessorDraft): Promise<void> {
  try {
    await api.post('/admin/professors', draft)
  } catch (error) {
    throw requestError(error, 'Não foi possível cadastrar o Professor.')
  }
}

export async function updateProfessorStatus(
  professor: Professor,
): Promise<void> {
  try {
    const digits = professor.whatsapp_number.replace(/^\+55/, '')
    await api.put(`/admin/professors/${professor.id}`, {
      username: professor.username,
      display_name: professor.display_name,
      whatsapp_number: digits,
      is_active: !professor.is_active,
    })
  } catch (error) {
    throw requestError(error, 'Não foi possível atualizar o Professor.')
  }
}

export async function resetProfessorPassword(
  professorId: number,
  password: string,
): Promise<void> {
  try {
    await api.post(`/admin/professors/${professorId}/password`, { password })
  } catch (error) {
    throw requestError(error, 'Não foi possível redefinir a senha.')
  }
}
