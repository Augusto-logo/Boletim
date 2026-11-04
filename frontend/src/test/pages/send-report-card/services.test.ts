import { afterEach, describe, expect, it, vi } from 'vitest'

import { api } from '@api/client'
import {
  getReportCardSelectionOptions,
  sendReportCard,
} from '@pages/send-report-card/services'

describe('send report-card services', () => {
  afterEach(() => vi.restoreAllMocks())

  it('loads nested current-period choices for the sending form', async () => {
    const options = {
      academic_year: 2025,
      academic_term: 1,
      courses: [
        {
          course_id: 3,
          course_name: 'Agrimensura',
          classes: [
            {
              class_name: '1A',
              students: [{ report_card_id: 9, student_name: 'Ana' }],
            },
          ],
        },
      ],
    }
    const get = vi.spyOn(api, 'get').mockResolvedValue({ data: options })

    await expect(getReportCardSelectionOptions()).resolves.toEqual(options)
    expect(get).toHaveBeenCalledWith('/report-cards/options')
  })

  it('sends one selected report card to one phone', async () => {
    const post = vi
      .spyOn(api, 'post')
      .mockResolvedValue({ data: { status: 'sent' } })

    await expect(sendReportCard(9, '5533999999999')).resolves.toBeUndefined()
    expect(post).toHaveBeenCalledWith('/whatsapp/send-pdf', {
      report_card_id: 9,
      phone: '5533999999999',
    })
  })
})
