import {
  cleanup,
  render,
  screen,
  waitFor,
  within,
} from '@testing-library/react'
import userEvent, { type UserEvent } from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { ReportCardBatchUpload } from '@pages/report-cards/reportCardBatchUpload'
import * as reportCardServices from '@pages/report-cards/services'
import type { ReportCardBatch } from '@pages/report-cards/types'

const megabyte = 1024 * 1024

function pdfFile(name: string, content = '%PDF-1.7'): File {
  return new File([content], name, { type: 'application/pdf' })
}

function sizedPdf(name: string, size: number): File {
  const file = pdfFile(name)
  Object.defineProperty(file, 'size', { value: size })
  return file
}

function batchFor(id: number): ReportCardBatch {
  return {
    batch_id: id,
    course: 'Agrimensura',
    class_name: '1A',
    academic_year: 2025,
    academic_term: 1,
    report_count: 10,
  }
}

function uploadResultFor(id: number) {
  return { batches: [batchFor(id)] }
}

function apiFailure(status: number, detail: string) {
  return {
    isAxiosError: true,
    response: {
      status,
      data: { type: 'about:blank', title: 'Falha', status, detail },
    },
  }
}

async function openUpload(user: UserEvent) {
  render(<ReportCardBatchUpload onUploaded={vi.fn()} />)
  await user.click(screen.getByRole('button', { name: 'Enviar lotes' }))
  return screen.findByRole('dialog', { name: 'Enviar lotes de boletins' })
}

function fileInput(dialog: HTMLElement) {
  return within(dialog).getByLabelText(
    'Arquivos PDF para envio',
  ) as HTMLInputElement
}

describe('ReportCardBatchUpload', () => {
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
  })

  afterEach(() => {
    cleanup()
    vi.restoreAllMocks()
  })

  it('accepts up to 20 PDFs and rejects the excess', async () => {
    const user = userEvent.setup({ applyAccept: false })
    const dialog = await openUpload(user)
    const files = Array.from({ length: 21 }, (_, index) =>
      pdfFile(`lote-${index + 1}.pdf`),
    )

    await user.upload(fileInput(dialog), files)

    const list = within(dialog).getByRole('list', {
      name: 'Arquivos selecionados',
    })
    expect(within(list).getAllByRole('listitem')).toHaveLength(20)
    expect(
      within(dialog).getByText(/no máximo 20 PDFs por envio/),
    ).toBeInTheDocument()
  })

  it('rejects files above 20 MB and files that are not PDFs', async () => {
    const user = userEvent.setup({ applyAccept: false })
    const dialog = await openUpload(user)

    await user.upload(fileInput(dialog), [
      sizedPdf('grande.pdf', 21 * megabyte),
      new File(['texto'], 'nota.txt', { type: 'text/plain' }),
    ])

    expect(
      within(dialog).getByText(/"grande\.pdf" excede o limite de 20 MB/),
    ).toBeInTheDocument()
    expect(
      within(dialog).getByText(/"nota\.txt" não é um PDF válido/),
    ).toBeInTheDocument()
    expect(
      within(dialog).queryByRole('list', { name: 'Arquivos selecionados' }),
    ).not.toBeInTheDocument()
  })

  it('rejects a selection above 200 MB', async () => {
    const user = userEvent.setup({ applyAccept: false })
    const dialog = await openUpload(user)
    const files = Array.from({ length: 11 }, (_, index) =>
      sizedPdf(`grande-${index + 1}.pdf`, 19 * megabyte),
    )

    await user.upload(fileInput(dialog), files)

    expect(
      within(dialog).getByText(/A seleção excede o limite de 200 MB/),
    ).toBeInTheDocument()
    expect(
      within(dialog).queryByRole('list', { name: 'Arquivos selecionados' }),
    ).not.toBeInTheDocument()
  })

  it('keeps at most three uploads running and queues the rest', async () => {
    const user = userEvent.setup({ applyAccept: false })
    const dialog = await openUpload(user)
    const upload = vi.spyOn(reportCardServices, 'uploadReportCardBatch')
    let active = 0
    let maxActive = 0
    const pending: Array<() => void> = []

    upload.mockImplementation(() => {
      active += 1
      maxActive = Math.max(maxActive, active)
      return new Promise((resolve) => {
        pending.push(() => {
          active -= 1
          resolve(uploadResultFor(1))
        })
      })
    })

    await user.upload(
      fileInput(dialog),
      Array.from({ length: 5 }, (_, index) => pdfFile(`lote-${index + 1}.pdf`)),
    )
    await user.click(
      within(dialog).getByRole('button', { name: 'Enviar 5 lotes' }),
    )

    await waitFor(() => expect(upload).toHaveBeenCalledTimes(3))
    expect(maxActive).toBe(3)

    pending.shift()?.()
    await waitFor(() => expect(upload).toHaveBeenCalledTimes(4))

    pending.shift()?.()
    await waitFor(() => expect(upload).toHaveBeenCalledTimes(5))
    expect(maxActive).toBe(3)

    while (pending.length) pending.shift()?.()
    expect(
      await within(dialog).findByText('Resumo do envio'),
    ).toBeInTheDocument()
    expect(within(dialog).getByText('Concluídos: 5')).toBeInTheDocument()
  })

  it('classifies success, duplicate and invalid results separately', async () => {
    const user = userEvent.setup({ applyAccept: false })
    const dialog = await openUpload(user)
    const upload = vi
      .spyOn(reportCardServices, 'uploadReportCardBatch')
      .mockImplementation((file) => {
        if (file.name === 'ok.pdf') {
          return Promise.resolve(uploadResultFor(1))
        }
        if (file.name === 'duplicado.pdf') {
          return Promise.reject(apiFailure(409, 'Este lote já foi enviado.'))
        }
        return Promise.reject(apiFailure(422, 'O PDF não pôde ser processado.'))
      })

    await user.upload(fileInput(dialog), [
      pdfFile('ok.pdf'),
      pdfFile('duplicado.pdf'),
      pdfFile('invalido.pdf'),
    ])
    await user.click(
      within(dialog).getByRole('button', { name: 'Enviar 3 lotes' }),
    )

    expect(
      await within(dialog).findByText('Resumo do envio'),
    ).toBeInTheDocument()
    const list = within(dialog).getByRole('list', {
      name: 'Arquivos selecionados',
    })
    expect(within(list).getByText('Concluído')).toBeInTheDocument()
    expect(within(list).getByText('Duplicado')).toBeInTheDocument()
    expect(within(list).getByText('Inválido')).toBeInTheDocument()
    expect(within(dialog).getByText('Concluídos: 1')).toBeInTheDocument()
    expect(within(dialog).getByText('Duplicados: 1')).toBeInTheDocument()
    expect(within(dialog).getByText('Inválidos: 1')).toBeInTheDocument()
    expect(within(dialog).getByText('Falhas: 0')).toBeInTheDocument()
    expect(upload).toHaveBeenCalledTimes(3)
    expect(dialog).not.toHaveTextContent(/senha/i)
  })

  it('shows all classes returned by one multi-class upload', async () => {
    const user = userEvent.setup({ applyAccept: false })
    const dialog = await openUpload(user)
    vi.spyOn(reportCardServices, 'uploadReportCardBatch').mockResolvedValue({
      batches: [
        { ...batchFor(1), class_name: '1A' },
        { ...batchFor(2), class_name: '2A', report_count: 35 },
      ],
    })

    await user.upload(fileInput(dialog), pdfFile('multi.pdf'))
    await user.click(
      within(dialog).getByRole('button', { name: 'Enviar 1 lote' }),
    )

    expect(
      await within(dialog).findByText(
        '2 lotes importados: 1A (10 boletins), 2A (35 boletins).',
      ),
    ).toBeInTheDocument()
  })

  it('retries only transient failures', async () => {
    const user = userEvent.setup({ applyAccept: false })
    const dialog = await openUpload(user)
    const attempts: string[] = []
    const upload = vi
      .spyOn(reportCardServices, 'uploadReportCardBatch')
      .mockImplementation((file) => {
        attempts.push(file.name)
        if (file.name === 'ok.pdf') {
          return Promise.resolve(uploadResultFor(1))
        }
        if (file.name === 'duplicado.pdf') {
          return Promise.reject(apiFailure(409, 'Este lote já foi enviado.'))
        }
        if (attempts.filter((name) => name === 'instavel.pdf').length === 1) {
          return Promise.reject(
            apiFailure(500, 'Não foi possível salvar o lote de boletins.'),
          )
        }
        return Promise.resolve(uploadResultFor(2))
      })

    await user.upload(fileInput(dialog), [
      pdfFile('ok.pdf'),
      pdfFile('duplicado.pdf'),
      pdfFile('instavel.pdf'),
    ])
    await user.click(
      within(dialog).getByRole('button', { name: 'Enviar 3 lotes' }),
    )

    expect(await within(dialog).findByText('Falhas: 1')).toBeInTheDocument()
    await user.click(
      within(dialog).getByRole('button', {
        name: 'Tentar novamente falhas',
      }),
    )

    await waitFor(() =>
      expect(within(dialog).getByText('Falhas: 0')).toBeInTheDocument(),
    )
    expect(within(dialog).getByText('Concluídos: 2')).toBeInTheDocument()
    expect(within(dialog).getByText('Duplicados: 1')).toBeInTheDocument()
    expect(attempts.filter((name) => name === 'instavel.pdf')).toHaveLength(2)
    expect(attempts.filter((name) => name === 'duplicado.pdf')).toHaveLength(1)
    expect(
      within(dialog).queryByRole('button', {
        name: 'Tentar novamente falhas',
      }),
    ).not.toBeInTheDocument()
    expect(upload).toHaveBeenCalledTimes(4)
  })

  it('exposes the dialog, the file input and progress through aria-live', async () => {
    const user = userEvent.setup({ applyAccept: false })
    const dialog = await openUpload(user)

    expect(dialog).toHaveAttribute(
      'aria-labelledby',
      'report-card-batch-form-title',
    )
    expect(within(dialog).getByRole('button', { name: 'Fechar' })).toBeEnabled()
    const input = fileInput(dialog)
    expect(input).toHaveAttribute('type', 'file')
    expect(input).toHaveAttribute('multiple')

    await user.upload(input, pdfFile('lote.pdf'))

    expect(dialog.querySelector('[aria-live="polite"]')).toHaveTextContent(
      '1 arquivo selecionado.',
    )
    expect(
      within(dialog).getByRole('progressbar', {
        name: 'Progresso de lote.pdf',
      }),
    ).toHaveAttribute('value', '0')
  })
})
