import type {
  UserAccount,
  UserDraft,
  UserEditDraft,
  UserEditPayload,
  UserUpdatePayload,
} from './types'

export function userUpdatePayload(user: UserAccount): UserUpdatePayload {
  return {
    is_active: !user.is_active,
  }
}

export function validateUserDraft(draft: UserDraft): Record<string, string> {
  const errors: Record<string, string> = {}
  if (!draft.display_name.trim())
    errors.display_name = 'Informe o nome completo.'
  if (!draft.username.trim()) errors.username = 'Informe o usuário.'
  if (!draft.password) errors.password = 'Informe a senha temporária.'
  return errors
}

export function userEditPayload(draft: UserEditDraft): UserEditPayload {
  return {
    display_name: draft.display_name.trim(),
    username: draft.username.trim(),
  }
}

export function validateUserEditDraft(
  draft: UserEditDraft,
): Record<string, string> {
  const errors: Record<string, string> = {}
  if (!draft.display_name.trim())
    errors.display_name = 'Informe o nome completo.'
  if (!draft.username.trim()) errors.username = 'Informe o usuário.'
  return errors
}

export function userFieldErrors(
  errors: Record<string, string>,
): Record<string, string> {
  const fieldMap: Record<string, string> = {
    name: 'display_name',
  }
  return Object.fromEntries(
    Object.entries(errors).map(([field, message]) => [
      fieldMap[field] ?? field,
      message,
    ]),
  )
}
