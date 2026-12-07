import type {
  Profile,
  ProfileApiResponse,
  ProfileField,
  ProfileUpdatePayload,
} from './types'

export type ProfileErrors = Partial<Record<ProfileField, string>>
export type PasswordErrors = Partial<
  Record<'current_password' | 'new_password' | 'confirmation', string>
>

export function toProfile(data: ProfileApiResponse): Profile {
  return {
    display_name: data.name ?? '',
    username: data.username,
  }
}

export function prepareProfileUpdate(
  profile: Profile,
  includeUsername: boolean,
): ProfileUpdatePayload {
  return {
    name: profile.display_name.trim(),
    ...(includeUsername ? { username: profile.username.trim() } : {}),
  }
}

export function validateProfile(
  profile: Profile,
  options: { usernameReadOnly: boolean },
): ProfileErrors {
  const errors: ProfileErrors = {}
  const displayName = profile.display_name.trim()
  if (!displayName) errors.display_name = 'Informe o nome de exibição.'
  if (!options.usernameReadOnly) {
    if (!profile.username.trim()) errors.username = 'Informe o username.'
  }
  return errors
}

export function validatePassword(
  currentPassword: string,
  newPassword: string,
  confirmation: string,
): PasswordErrors {
  const errors: PasswordErrors = {}
  if (!currentPassword) errors.current_password = 'Informe sua senha atual.'
  if (!newPassword) errors.new_password = 'Informe a nova senha.'
  if (!confirmation) errors.confirmation = 'Confirme a nova senha.'
  else if (newPassword !== confirmation)
    errors.confirmation = 'As senhas não correspondem.'
  return errors
}

export function hasErrors(errors: object): boolean {
  return Object.values(errors).some(Boolean)
}
