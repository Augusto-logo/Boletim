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

export type ProfessorUpdatePayload = {
  is_active: boolean
}
