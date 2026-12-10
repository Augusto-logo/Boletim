import { MemoryRouter } from 'react-router-dom'
import {
  cleanup,
  render,
  screen,
  waitFor,
  within,
} from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { ReportCardsPage } from '@pages/report-cards/ReportCardsPage'
import * as reportCardServices from '@pages/report-cards/services'
import type {
  Course,
  CourseDeletionResult,
  ReportCardBatch,
} from '@pages/report-cards/types'

const batches: ReportCardBatch[] = [
  {
    batch_id: 1,
    course: 'Agrimensura',
    class_name: '1A',
    academic_year: 2025,
    academic_term: 1,
    report_count: 41,
  },
  {
    batch_id: 2,
    course: 'Edificações',
    class_name: '2B',
    academic_year: 2024,
    academic_term: 3,
    report_count: 32,
  },
]
const courses: Course[] = [{ id: 1, name: 'Agrimensura' }]

const deletedCourse: CourseDeletionResult = {
  course_id: 1,
  course_name: 'Agrimensura',
  deleted: true,
  initial_batch_count: 1,
  initial_report_card_count: 41,
  deleted_batch_count: 1,
  deleted_report_card_count: 41,
  deleted_file_count: 41,
  missing_file_count: 0,
  remaining_batch_count: 0,
  remaining_report_card_count: 0,
  errors: [],
  error_count: 0,
}

describe('ReportCardsPage', () => {
  beforeEach(() => {
    Object.defineProperty(HTMLDialogElement.prototype, 'showModal', {
      configurable: true,
      value(this: HTMLDialogElement) {
        this.setAttribute('open', '')
      },
    })
    Object.defineProperty(HTMLDialogElement.prototype, 'close', {
      configurable: true,
      value(this: HTMLDialogElement) {
        this.removeAttribute('open')
      },
    })
    vi.spyOn(reportCardServices, 'getReportCardBatches').mockResolvedValue(
      batches,
    )
    vi.spyOn(reportCardServices, 'getCourses').mockResolvedValue(courses)
  })

  afterEach(() => {
    cleanup()
    vi.restoreAllMocks()
  })

  it('lists every batch with its student count and filters the table', async () => {
    const user = userEvent.setup()
    render(
      <MemoryRouter>
        <ReportCardsPage />
      </MemoryRouter>,
    )

    expect(await screen.findByText('Agrimensura')).toBeInTheDocument()
    expect(screen.getByText('Edificações')).toBeInTheDocument()
    expect(screen.getByText('41')).toBeInTheDocument()
    expect(screen.getByText('32')).toBeInTheDocument()

    await user.type(screen.getByLabelText('Buscar lote'), '2B')
    expect(screen.getByText('Edificações')).toBeInTheDocument()
    expect(screen.queryByText('Agrimensura')).not.toBeInTheDocument()
  })

  it('opens the batch upload dialog and refreshes the list after upload', async () => {
    const user = userEvent.setup()
    const uploadedBatch: ReportCardBatch = {
      batch_id: 3,
      course: 'Agrimensura',
      class_name: '3C',
      academic_year: 2025,
      academic_term: 2,
      report_count: 25,
    }
    vi.mocked(reportCardServices.getReportCardBatches)
      .mockResolvedValueOnce(batches)
      .mockResolvedValueOnce([...batches, uploadedBatch])
    const upload = vi
      .spyOn(reportCardServices, 'uploadReportCardBatch')
      .mockResolvedValue(uploadedBatch)
    render(
      <MemoryRouter>
        <ReportCardsPage />
      </MemoryRouter>,
    )

    await user.click(screen.getByRole('button', { name: 'Enviar lotes' }))
    const dialog = await screen.findByRole('dialog', {
      name: 'Enviar lotes de boletins',
    })
    const file = new File(['%PDF-1.7'], 'lote.pdf', { type: 'application/pdf' })
    await user.upload(
      within(dialog).getByLabelText('Arquivos PDF para envio'),
      file,
    )
    await user.click(
      within(dialog).getByRole('button', { name: 'Enviar 1 lote' }),
    )

    await waitFor(() =>
      expect(upload).toHaveBeenCalledWith(file, expect.any(Function)),
    )
    expect(
      await within(dialog).findByText('Resumo do envio'),
    ).toBeInTheDocument()
    expect(within(dialog).getByText('Concluídos: 1')).toBeInTheDocument()
    expect(
      await screen.findByText('25', { selector: 'span' }),
    ).toBeInTheDocument()
    expect(screen.getByText(/Lote cadastrado: 25 boletins/)).toBeInTheDocument()
  })

  it('creates and renames courses inside the course management dialog', async () => {
    const user = userEvent.setup()
    const create = vi
      .spyOn(reportCardServices, 'createCourse')
      .mockResolvedValue({ id: 2, name: 'Edificações' })
    const update = vi
      .spyOn(reportCardServices, 'updateCourse')
      .mockResolvedValue({ id: 1, name: 'Agrimensura Técnica' })
    render(
      <MemoryRouter>
        <ReportCardsPage />
      </MemoryRouter>,
    )

    expect(await screen.findByText('Edificações')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Gerenciar Cursos' }))
    const dialog = await screen.findByRole('dialog', {
      name: 'Gerenciar Cursos',
    })
    await user.type(
      within(dialog).getByLabelText('Nome do novo Curso'),
      'Edificações',
    )
    await user.click(within(dialog).getByRole('button', { name: 'Cadastrar' }))
    await waitFor(() => expect(create).toHaveBeenCalledWith('Edificações'))
    expect(await within(dialog).findByText('Edificações')).toBeInTheDocument()

    await user.click(
      within(dialog).getByRole('button', {
        name: 'Renomear Curso Agrimensura',
      }),
    )
    const renameInput = within(dialog).getByRole('textbox', {
      name: 'Renomear Curso Agrimensura',
    })
    await user.clear(renameInput)
    await user.type(renameInput, 'Agrimensura Técnica')
    await user.click(within(dialog).getByRole('button', { name: 'Salvar' }))
    await waitFor(() =>
      expect(update).toHaveBeenCalledWith(1, 'Agrimensura Técnica'),
    )
    expect(
      await within(dialog).findByText('Agrimensura Técnica'),
    ).toBeInTheDocument()
  })

  it('confirms course deletion and explains the associated data removal', async () => {
    const user = userEvent.setup()
    const remove = vi
      .spyOn(reportCardServices, 'deleteCourse')
      .mockResolvedValue(deletedCourse)
    render(
      <MemoryRouter>
        <ReportCardsPage />
      </MemoryRouter>,
    )

    expect(await screen.findByText('41')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Gerenciar Cursos' }))
    const dialog = await screen.findByRole('dialog', {
      name: 'Gerenciar Cursos',
    })
    await user.click(
      within(dialog).getByRole('button', { name: 'Excluir Curso Agrimensura' }),
    )
    const confirmation = await screen.findByRole('dialog', {
      name: 'Excluir Curso?',
    })
    expect(confirmation).toHaveTextContent('1 lote e 41 boletins individuais')
    await user.click(
      within(confirmation).getByRole('button', { name: 'Excluir Curso' }),
    )

    await waitFor(() => expect(remove).toHaveBeenCalledWith(1))
    expect(
      await within(dialog).findByText(/Curso Agrimensura excluído/),
    ).toBeInTheDocument()
    expect(
      within(dialog).queryByText('Agrimensura', { selector: 'span' }),
    ).not.toBeInTheDocument()
  })

  it('confirms batch deletion and refreshes the table', async () => {
    const user = userEvent.setup()
    const remove = vi
      .spyOn(reportCardServices, 'deleteReportCardBatch')
      .mockResolvedValue({
        batch_id: 1,
        course: 'Agrimensura',
        class_name: '1A',
        academic_year: 2025,
        academic_term: 1,
        deleted: true,
        initial_report_card_count: 41,
        deleted_report_card_count: 41,
        deleted_file_count: 41,
        missing_file_count: 0,
        remaining_report_card_count: 0,
        errors: [],
        error_count: 0,
      })
    vi.mocked(reportCardServices.getReportCardBatches)
      .mockResolvedValueOnce(batches)
      .mockResolvedValueOnce([batches[1]])
    render(
      <MemoryRouter>
        <ReportCardsPage />
      </MemoryRouter>,
    )

    await user.click(
      await screen.findByRole('button', {
        name: 'Excluir lote de Agrimensura, turma 1A',
      }),
    )
    const confirmation = await screen.findByRole('dialog', {
      name: 'Excluir lote de boletins?',
    })
    expect(confirmation).toHaveTextContent('Período letivo: 2025 / 1')
    await user.click(
      within(confirmation).getByRole('button', { name: 'Excluir lote' }),
    )

    await waitFor(() => expect(remove).toHaveBeenCalledWith(1))
    expect(
      await screen.findByText(
        'Lote excluído: 41 boletins e 41 PDFs removidos.',
      ),
    ).toBeInTheDocument()
    expect(screen.queryByText('Agrimensura')).not.toBeInTheDocument()
    expect(screen.getByText('Edificações')).toBeInTheDocument()
  })

  it('shows a partial batch deletion and keeps the remaining lot visible', async () => {
    const user = userEvent.setup()
    vi.spyOn(reportCardServices, 'deleteReportCardBatch').mockResolvedValue({
      batch_id: 1,
      course: 'Agrimensura',
      class_name: '1A',
      academic_year: 2025,
      academic_term: 1,
      deleted: false,
      initial_report_card_count: 41,
      deleted_report_card_count: 40,
      deleted_file_count: 40,
      missing_file_count: 0,
      remaining_report_card_count: 1,
      errors: ['PDF sem permissão de exclusão.'],
      error_count: 1,
    })
    vi.mocked(reportCardServices.getReportCardBatches)
      .mockResolvedValueOnce(batches)
      .mockResolvedValueOnce([{ ...batches[0], report_count: 1 }, batches[1]])
    render(
      <MemoryRouter>
        <ReportCardsPage />
      </MemoryRouter>,
    )

    await user.click(
      await screen.findByRole('button', {
        name: 'Excluir lote de Agrimensura, turma 1A',
      }),
    )
    const confirmation = await screen.findByRole('dialog', {
      name: 'Excluir lote de boletins?',
    })
    await user.click(
      within(confirmation).getByRole('button', { name: 'Excluir lote' }),
    )

    expect(
      await screen.findByText(
        /Exclusão parcial: 40 boletins e 40 PDFs removidos; 1 boletim permanece no lote/,
      ),
    ).toBeInTheDocument()
    expect(screen.getByText('Agrimensura')).toBeInTheDocument()
    expect(screen.getByText('1', { selector: 'span' })).toBeInTheDocument()
  })
})
