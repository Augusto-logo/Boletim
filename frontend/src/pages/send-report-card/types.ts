export type ReportCardSelectionOptions = {
  academic_year: number
  academic_term: number
  courses: ReportCardSelectionCourse[]
}

export type ReportCardSelectionCourse = {
  course_id: number
  course_name: string
  classes: ReportCardSelectionClass[]
}

export type ReportCardSelectionClass = {
  class_name: string
  students: ReportCardSelectionStudent[]
}

export type ReportCardSelectionStudent = {
  report_card_id: number
  student_name: string
}
