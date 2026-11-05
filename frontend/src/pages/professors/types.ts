export type Professor = {
  id: number
  username: string
  display_name: string
  whatsapp_number: string
  is_active: boolean
  course_ids: number[]
}

export type ProfessorCourse = {
  id: number
  name: string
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

export type ProfessorEditDraft = {
  display_name: string
  username: string
  course_ids: number[]
}

export type ProfessorEditPayload = ProfessorEditDraft
