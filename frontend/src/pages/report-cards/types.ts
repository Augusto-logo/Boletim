export type Course = {
  id: number
  name: string
}

export type AcademicPeriod = {
  academic_year: number
  academic_term: number
}

export type BatchUploadResult = {
  batch_id: number
  course: string
  class_name: string
  academic_year: number
  academic_term: number
  report_count: number
}

export type ReportCard = {
  course: string
  class_name: string
  academic_year: number
  academic_term: number
  report_card_id: number
  student_name: string
}

export type ReportCardSearch = {
  course_id: number
  class_name: string
  academic_year?: number
  academic_term?: number
}
