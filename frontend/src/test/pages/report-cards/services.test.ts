import type { AxiosProgressEvent } from 'axios'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { api } from '@api/client'
import {
  createCourse,
  deleteCourse,
  deleteReportCardBatch,
  getCourses,
  getReportCardBatches,
  updateCourse,
  uploadReportCardBatch,
} from '@pages/report-cards/services'

describe('report-card services', () => {
  afterEach(() => vi.restoreAllMocks())

  it('loads batch summaries from the administrator endpoint', async () => {
    const batches = [
      {
        batch_id: 2,
        course: 'Agrimensura',
        class_name: '1A',
        academic_year: 2025,
        academic_term: 1,
        report_count: 10,
      },
    ]
    const get = vi.spyOn(api, 'get').mockResolvedValue({ data: batches })

    await expect(getReportCardBatches()).resolves.toEqual(batches)
    expect(get).toHaveBeenCalledWith('/report-cards/batches')
  })

  it('uploads a PDF batch as multipart form data', async () => {
    const result = {
      batch_id: 4,
      course: 'Agrimensura',
      class_name: '1A',
      academic_year: 2025,
      academic_term: 1,
      report_count: 10,
    }
    const post = vi.spyOn(api, 'post').mockResolvedValue({ data: result })
    const file = new File(['%PDF-1.7'], 'lote.pdf', { type: 'application/pdf' })

    await expect(uploadReportCardBatch(file)).resolves.toEqual(result)
    expect(post).toHaveBeenCalledWith(
      '/report-cards/batches',
      expect.any(FormData),
      {
        headers: { 'Content-Type': 'multipart/form-data' },
        onUploadProgress: expect.any(Function),
      },
    )
  })

  it('reports the upload progress percentage', async () => {
    const result = {
      batch_id: 4,
      course: 'Agrimensura',
      class_name: '1A',
      academic_year: 2025,
      academic_term: 1,
      report_count: 10,
    }
    vi.spyOn(api, 'post').mockImplementation((_url, _body, config) => {
      config?.onUploadProgress?.({
        loaded: 50,
        total: 100,
      } as AxiosProgressEvent)
      return Promise.resolve({ data: result })
    })
    const progress = vi.fn()
    const file = new File(['%PDF-1.7'], 'lote.pdf', { type: 'application/pdf' })

    await expect(uploadReportCardBatch(file, progress)).resolves.toEqual(result)
    expect(progress).toHaveBeenCalledWith(50)
  })

  it('uses the course CRUD endpoints', async () => {
    const course = { id: 3, name: 'Edificações' }
    const get = vi.spyOn(api, 'get').mockResolvedValue({ data: [course] })
    await expect(getCourses()).resolves.toEqual([course])
    expect(get).toHaveBeenCalledWith('/courses')

    const post = vi.spyOn(api, 'post').mockResolvedValue({ data: course })
    await expect(createCourse('Edificações')).resolves.toEqual(course)
    expect(post).toHaveBeenCalledWith('/courses', { name: 'Edificações' })

    const patch = vi.spyOn(api, 'patch').mockResolvedValue({ data: course })
    await expect(updateCourse(3, 'Edificações')).resolves.toEqual(course)
    expect(patch).toHaveBeenCalledWith('/courses/3', { name: 'Edificações' })

    const courseDeletion = { course_id: 3, deleted: true }
    const deleteRequest = vi
      .spyOn(api, 'delete')
      .mockResolvedValue({ data: courseDeletion })
    await expect(deleteCourse(3)).resolves.toEqual(courseDeletion)
    expect(deleteRequest).toHaveBeenNthCalledWith(1, '/courses/3')
  })

  it('deletes report-card batches through their dedicated endpoint', async () => {
    const result = { batch_id: 8, deleted: true }
    const remove = vi.spyOn(api, 'delete').mockResolvedValue({ data: result })

    await expect(deleteReportCardBatch(8)).resolves.toEqual(result)
    expect(remove).toHaveBeenCalledWith('/report-cards/batches/8')
  })
})
