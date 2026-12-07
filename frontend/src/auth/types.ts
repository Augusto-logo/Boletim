export type User = {
  id: number
  username: string
  display_name: string
  must_change_password: boolean
  is_active: boolean
  is_super_user: boolean
}

export type ApiUser = {
  id: number
  username: string
  name: string | null
  is_super_user: boolean
  is_deleted: boolean
  must_change_password: boolean
}

export type TokenResponse = {
  access_token: string
  token_type: 'bearer'
}
