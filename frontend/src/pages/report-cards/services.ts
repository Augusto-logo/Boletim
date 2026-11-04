import { api } from '@api/client'
import type {
  BatchDeletionResult,
  BatchUploadResult,
  Course,
  CourseDeletionResult,
  ReportCardBatch,
} from './types'

export async function getReportCardBatches(): Promise<ReportCardBatch[]> {
  const { data } = await api.get<ReportCardBatch[]>('/report-cards/batches')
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

export async function deleteReportCardBatch(
  batchId: number,
): Promise<BatchDeletionResult> {
  const { data } = await api.delete<BatchDeletionResult>(
    `/report-cards/batches/${batchId}`,
  )
  return data
}

export async function getCourses(): Promise<Course[]> {
  const { data } = await api.get<Course[]>('/courses')
  return data
}

export async function createCourse(name: string): Promise<Course> {
  const { data } = await api.post<Course>('/courses', { name })
  return data
}

export async function updateCourse(
  courseId: number,
  name: string,
): Promise<Course> {
  const { data } = await api.patch<Course>(`/courses/${courseId}`, { name })
  return data
}

export async function deleteCourse(
  courseId: number,
): Promise<CourseDeletionResult> {
  const { data } = await api.delete<CourseDeletionResult>(
    `/courses/${courseId}`,
  )
  return data
}
