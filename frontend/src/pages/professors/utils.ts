import { nationalPhoneDigits, validateBrazilPhone } from '@utils/phoneUtils'
import type { Professor, ProfessorDraft, ProfessorUpdatePayload } from './types'

export function professorUpdatePayload(
  professor: Professor,
): ProfessorUpdatePayload {
  return {
    username: professor.username,
    display_name: professor.display_name,
    whatsapp_number: nationalPhoneDigits(professor.whatsapp_number),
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
  if (!draft.whatsapp_number) {
    errors.whatsapp_number = 'Informe o WhatsApp.'
  } else {
    const phoneError = validateBrazilPhone(draft.whatsapp_number)
    if (phoneError) errors.whatsapp_number = phoneError
  }
  if (!draft.password) errors.password = 'Informe a senha temporária.'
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
