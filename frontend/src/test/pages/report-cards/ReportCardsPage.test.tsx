import { MemoryRouter } from 'react-router-dom'
import { cleanup, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { ReportCardsPage } from '@pages/report-cards/ReportCardsPage'
import * as reportCardServices from '@pages/report-cards/services'

describe('ReportCardsPage', () => {
  beforeEach(() => {
    vi.spyOn(reportCardServices, 'getCourses').mockResolvedValue([
      { id: 2, name: 'Agrimensura' },
    ])
    vi.spyOn(reportCardServices, 'getCurrentAcademicPeriod').mockResolvedValue({
      academic_year: 2025,
      academic_term: 1,
    })
  })

  afterEach(() => {
    cleanup()
    vi.restoreAllMocks()
  })

  it('searches individual report cards by course, class, and current period', async () => {
    const user = userEvent.setup()
    const search = vi
      .spyOn(reportCardServices, 'searchReportCards')
      .mockResolvedValue([
        {
          course: 'Agrimensura',
          class_name: '1A',
          academic_year: 2025,
          academic_term: 1,
          report_card_id: 7,
          student_name: 'Estudante Exemplo',
        },
      ])
    render(
      <MemoryRouter>
        <ReportCardsPage />
      </MemoryRouter>,
    )

    await screen.findByDisplayValue('2025')
    await user.type(screen.getByLabelText('Turma'), '1A')
    await user.click(screen.getByRole('button', { name: 'Consultar boletins' }))

    await waitFor(() =>
      expect(search).toHaveBeenCalledWith({
        course_id: 2,
        class_name: '1A',
        academic_year: 2025,
        academic_term: 1,
      }),
    )
    expect(await screen.findByText('Estudante Exemplo')).toBeInTheDocument()
  })

  it('uploads a PDF batch and shows the returned summary', async () => {
    const user = userEvent.setup()
    const upload = vi
      .spyOn(reportCardServices, 'uploadReportCardBatch')
      .mockResolvedValue({
        batch_id: 4,
        course: 'Agrimensura',
        class_name: '1A',
        academic_year: 2025,
        academic_term: 1,
        report_count: 10,
      })
    render(
      <MemoryRouter>
        <ReportCardsPage />
      </MemoryRouter>,
    )

    const file = new File(['%PDF-1.7'], 'lote.pdf', { type: 'application/pdf' })
    await user.upload(await screen.findByLabelText('Arquivo PDF'), file)
    await user.click(screen.getByRole('button', { name: 'Enviar lote' }))

    await waitFor(() => expect(upload).toHaveBeenCalledWith(file))
    expect(
      await screen.findByText(/Lote cadastrado: 10 boletins/),
    ).toBeInTheDocument()
  })
})
