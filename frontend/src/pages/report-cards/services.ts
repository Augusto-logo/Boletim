import { api } from '@api/client'
import type {
  AcademicPeriod,
  BatchUploadResult,
  Course,
  ReportCard,
  ReportCardSearch,
} from './types'

export async function getCourses(): Promise<Course[]> {
  const { data } = await api.get<Course[]>('/courses')
  return data
}

export async function getCurrentAcademicPeriod(): Promise<AcademicPeriod> {
  const { data } = await api.get<AcademicPeriod>('/report-cards/current-period')
  return data
}

export async function uploadReportCardBatch(
  file: File,
): Promise<BatchUploadResult> {
  const formData = new FormData()
  formData.append('file', file)
  const { data } = await api.post<BatchUploadResult>(
    '/report-cards/batches',
    formData,
    { headers: { 'Content-Type': 'multipart/form-data' } },
  )
  return data
}

export async function searchReportCards(
  query: ReportCardSearch,
): Promise<ReportCard[]> {
  const { data } = await api.get<ReportCard[]>('/report-cards', {
    params: query,
  })
  return data
}
