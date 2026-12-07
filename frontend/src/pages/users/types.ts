export type UserAccount = {
  id: number
  username: string
  display_name: string
  is_active: boolean
  is_super_user: boolean
}

export type UserDraft = {
  username: string
  display_name: string
  password: string
}

export type UserUpdatePayload = {
  is_active: boolean
}

export type UserEditDraft = {
  display_name: string
  username: string
}

export type UserEditPayload = UserEditDraft
