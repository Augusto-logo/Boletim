export type User = {
  id: number
  username: string
  display_name: string
  role: 'administrator' | 'professor'
  must_change_password: boolean
  is_active: boolean
}
