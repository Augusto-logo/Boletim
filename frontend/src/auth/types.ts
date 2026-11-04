export type User = {
  id: number
  username: string
  display_name: string
  role: 'administrator' | 'professor'
  must_change_password: boolean
  is_active: boolean
  phone_number: string | null
  is_super_user: boolean
}

export type ApiUser = {
  id: number
  username: string
  name: string | null
  role: User['role']
  phone_number: string | null
  is_super_user: boolean
  is_deleted: boolean
  must_change_password: boolean
  course_ids: number[]
}

export type TokenResponse = {
  access_token: string
  token_type: 'bearer'
}
