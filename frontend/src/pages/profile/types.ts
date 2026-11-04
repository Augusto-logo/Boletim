export type Profile = {
  display_name: string
  username: string
  phone_number: string
}

export type ProfileApiResponse = {
  name: string | null
  username: string
  phone_number: string | null
}

export type ProfileUpdatePayload = {
  name: string
  username?: string
  phone_number: string | null
}

export type PasswordChangePayload = {
  current_password: string
  new_password: string
  confirmation: string
}

export type ProfileField = 'display_name' | 'username' | 'phone_number'
