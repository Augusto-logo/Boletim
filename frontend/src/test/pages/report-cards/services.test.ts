import { afterEach, describe, expect, it, vi } from 'vitest'

import { api } from '@api/client'
import {
  getCourses,
  getCurrentAcademicPeriod,
  searchReportCards,
  uploadReportCardBatch,
} from '@pages/report-cards/services'

describe('report-card services', () => {
  afterEach(() => vi.restoreAllMocks())

  it('loads the course list and current academic period', async () => {
    const courses = [{ id: 2, name: 'Agrimensura' }]
    const period = { academic_year: 2025, academic_term: 1 }
    const get = vi.spyOn(api, 'get')
    get
      .mockResolvedValueOnce({ data: courses })
      .mockResolvedValueOnce({ data: period })

    await expect(getCourses()).resolves.toEqual(courses)
    await expect(getCurrentAcademicPeriod()).resolves.toEqual(period)
    expect(get).toHaveBeenNthCalledWith(1, '/courses')
    expect(get).toHaveBeenNthCalledWith(2, '/report-cards/current-period')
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
      { headers: { 'Content-Type': 'multipart/form-data' } },
    )
  })

  it('searches individual report cards with filters', async () => {
    const reports = [
      {
        course: 'Agrimensura',
        class_name: '1A',
        academic_year: 2025,
        academic_term: 1,
        report_card_id: 7,
        student_name: 'Estudante Exemplo',
      },
    ]
    const get = vi.spyOn(api, 'get').mockResolvedValue({ data: reports })

    await expect(
      searchReportCards({
        course_id: 2,
        class_name: '1A',
        academic_year: 2025,
        academic_term: 1,
      }),
    ).resolves.toEqual(reports)
    expect(get).toHaveBeenCalledWith('/report-cards', {
      params: {
        course_id: 2,
        class_name: '1A',
        academic_year: 2025,
        academic_term: 1,
      },
    })
  })
})
