import { validateBrazilPhone } from '@utils/phoneUtils'
import type {
  Professor,
  ProfessorDraft,
  ProfessorEditDraft,
  ProfessorEditPayload,
  ProfessorUpdatePayload,
} from './types'

export function professorUpdatePayload(
  professor: Professor,
): ProfessorUpdatePayload {
  return {
    is_active: !professor.is_active,
  }
}

export function validateProfessorDraft(
  draft: ProfessorDraft,
): Record<string, string> {
  const errors: Record<string, string> = {}
  if (!draft.display_name.trim())
    errors.display_name = 'Informe o nome completo.'
  if (!draft.username.trim()) errors.username = 'Informe o usuário.'
  if (draft.whatsapp_number) {
    const phoneError = validateBrazilPhone(draft.whatsapp_number)
    if (phoneError) errors.whatsapp_number = phoneError
  }
  if (!draft.password) errors.password = 'Informe a senha temporária.'
  return errors
}

export function professorEditPayload(
  draft: ProfessorEditDraft,
): ProfessorEditPayload {
  return {
    display_name: draft.display_name.trim(),
    username: draft.username.trim(),
    course_ids: [...new Set(draft.course_ids)],
  }
}

export function validateProfessorEditDraft(
  draft: ProfessorEditDraft,
): Record<string, string> {
  const errors: Record<string, string> = {}
  if (!draft.display_name.trim())
    errors.display_name = 'Informe o nome completo.'
  if (!draft.username.trim()) errors.username = 'Informe o usuário.'
  return errors
}

export function professorFieldErrors(
  errors: Record<string, string>,
): Record<string, string> {
  const fieldMap: Record<string, string> = {
    name: 'display_name',
    phone_number: 'whatsapp_number',
  }
  return Object.fromEntries(
    Object.entries(errors).map(([field, message]) => [
      fieldMap[field] ?? field,
      message,
    ]),
  )
}
