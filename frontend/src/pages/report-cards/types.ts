export type ReportCardBatch = {
  batch_id: number
  course: string
  class_name: string
  academic_year: number
  academic_term: number
  report_count: number
  password?: string | null
}

export type BatchUploadResult = {
  batches: ReportCardBatch[]
}

export type Course = {
  id: number
  name: string
}

export type CourseDeletionResult = {
  course_id: number
  course_name: string
  deleted: boolean
  initial_batch_count: number
  initial_report_card_count: number
  deleted_batch_count: number
  deleted_report_card_count: number
  deleted_file_count: number
  missing_file_count: number
  remaining_batch_count: number
  remaining_report_card_count: number
  errors: string[]
  error_count: number
}

export type BatchDeletionResult = {
  batch_id: number
  course: string
  class_name: string
  academic_year: number
  academic_term: number
  deleted: boolean
  initial_report_card_count: number
  deleted_report_card_count: number
  deleted_file_count: number
  missing_file_count: number
  remaining_report_card_count: number
  errors: string[]
  error_count: number
}
