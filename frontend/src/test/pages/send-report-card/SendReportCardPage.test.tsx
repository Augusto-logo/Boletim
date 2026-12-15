import { MemoryRouter } from 'react-router-dom'
import { act, cleanup, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { AuthContext } from '@/auth/AuthContext'
import type { User } from '@/auth/types'
import { SendReportCardPage } from '@pages/send-report-card/SendReportCardPage'
import * as reportCardServices from '@pages/send-report-card/services'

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
          students: [{ report_card_id: 9, student_name: 'Ana Silva' }],
        },
      ],
    },
  ],
}

function renderPage(user: User | null = makeUser()) {
  return render(
    <MemoryRouter>
      <AuthContext.Provider
        value={{
          user,
          loading: false,
          refresh: vi.fn(),
          login: vi.fn(),
          logout: vi.fn(),
        }}
      >
        <SendReportCardPage />
      </AuthContext.Provider>
    </MemoryRouter>,
  )
}

function makeUser(): User {
  return {
    id: 3,
    username: 'servidor',
    display_name: 'Servidora Ana',
    must_change_password: false,
    is_active: true,
    is_super_user: false,
  }
}

async function chooseStudent(user: ReturnType<typeof userEvent.setup>) {
  await screen.findByRole('option', { name: 'Agrimensura' })
  await user.selectOptions(screen.getByLabelText('Curso'), '3')
  await user.selectOptions(screen.getByLabelText('Turma'), '1A')
  await user.selectOptions(screen.getByLabelText('Aluno'), '9')
}

describe('SendReportCardPage', () => {
  afterEach(() => {
    cleanup()
    vi.restoreAllMocks()
    vi.useRealTimers()
  })

  it('loads dependent course, class, and student choices', async () => {
    vi.spyOn(
      reportCardServices,
      'getReportCardSelectionOptions',
    ).mockResolvedValue(options)
    renderPage()

    await screen.findByRole('option', { name: 'Agrimensura' })
    await userEvent.setup().selectOptions(screen.getByLabelText('Curso'), '3')
    expect(screen.getByRole('option', { name: '1A' })).toBeInTheDocument()
    await userEvent.setup().selectOptions(screen.getByLabelText('Turma'), '1A')
    expect(
      screen.getByRole('option', { name: 'Ana Silva' }),
    ).toBeInTheDocument()
  })

  it('offers a single send button, never sending to the signed-in user', async () => {
    vi.spyOn(
      reportCardServices,
      'getReportCardSelectionOptions',
    ).mockResolvedValue(options)
    renderPage()

    await screen.findByRole('option', { name: 'Agrimensura' })
    expect(screen.queryByText(/para mim/i)).not.toBeInTheDocument()
    expect(screen.getAllByRole('button', { name: 'Enviar' })).toHaveLength(1)
    expect(screen.getByRole('button', { name: 'Enviar' })).toBeDisabled()
  })

  it('sends to the informed number and keeps the DDD after clearing', async () => {
    const user = userEvent.setup()
    vi.spyOn(
      reportCardServices,
      'getReportCardSelectionOptions',
    ).mockResolvedValue(options)
    const send = vi
      .spyOn(reportCardServices, 'sendReportCard')
      .mockResolvedValue(undefined)
    renderPage()

    await chooseStudent(user)
    await user.type(screen.getByLabelText('DDD'), '33')
    const sendButton = screen.getByRole('button', { name: 'Enviar' })
    expect(sendButton).toBeDisabled()
    await user.type(screen.getByLabelText('Número de telefone'), '999999999')
    expect(sendButton).toBeEnabled()
    await user.click(sendButton)

    expect(send).toHaveBeenCalledWith(9, '5533999999999')
    expect(await screen.findByRole('status')).toHaveTextContent(
      'O WhatsApp aceitou o envio do boletim.',
    )
    expect(screen.getByLabelText('DDD')).toHaveValue('33')
    expect(screen.getByLabelText('Número de telefone')).toHaveValue('')
    expect(screen.getByLabelText('Curso')).toHaveValue('')

    await user.click(screen.getByRole('button', { name: 'Limpar' }))
    expect(screen.getByLabelText('DDD')).toHaveValue('33')
    expect(screen.getByLabelText('Curso')).toHaveValue('')
  })

  it('requires both a report card and a valid number', async () => {
    const user = userEvent.setup()
    vi.spyOn(
      reportCardServices,
      'getReportCardSelectionOptions',
    ).mockResolvedValue(options)
    renderPage()

    await user.type(screen.getByLabelText('DDD'), '33')
    await user.type(screen.getByLabelText('Número de telefone'), '999999999')
    expect(screen.getByRole('button', { name: 'Enviar' })).toBeDisabled()

    await chooseStudent(user)
    expect(screen.getByRole('button', { name: 'Enviar' })).toBeEnabled()
  })

  it('rejects DDD and local prefixes outside backend rules before sending', async () => {
    const user = userEvent.setup()
    vi.spyOn(
      reportCardServices,
      'getReportCardSelectionOptions',
    ).mockResolvedValue(options)
    const send = vi.spyOn(reportCardServices, 'sendReportCard')
    renderPage()

    await chooseStudent(user)
    await user.type(screen.getByLabelText('DDD'), '20')
    await user.type(screen.getByLabelText('Número de telefone'), '199999999')

    expect(screen.getByRole('button', { name: 'Enviar' })).toBeDisabled()
    expect(send).not.toHaveBeenCalled()
    expect(screen.getByRole('alert')).toHaveTextContent(
      'Informe um DDD brasileiro válido.',
    )
  })

  it('shows safe guidance when WhatsApp cannot resolve the recipient', async () => {
    const user = userEvent.setup()
    vi.spyOn(
      reportCardServices,
      'getReportCardSelectionOptions',
    ).mockResolvedValue(options)
    vi.spyOn(reportCardServices, 'sendReportCard').mockRejectedValue({
      isAxiosError: true,
      response: {
        data: {
          type: 'about:blank',
          title: 'Dados inválidos',
          status: 422,
          detail:
            'Este número não foi localizado no WhatsApp. Confira o DDD e o número do destinatário.',
        },
      },
    })
    renderPage()

    await chooseStudent(user)
    await user.type(screen.getByLabelText('DDD'), '33')
    await user.type(screen.getByLabelText('Número de telefone'), '999999999')
    await user.click(screen.getByRole('button', { name: 'Enviar' }))

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Este número não foi localizado no WhatsApp.',
    )
  })

  it('warns not to automatically retry when the send result is uncertain', async () => {
    const user = userEvent.setup()
    vi.spyOn(
      reportCardServices,
      'getReportCardSelectionOptions',
    ).mockResolvedValue(options)
    vi.spyOn(reportCardServices, 'sendReportCard').mockRejectedValue({
      isAxiosError: true,
      response: {
        data: {
          type: 'about:blank',
          title: 'Falha em serviço externo',
          status: 502,
          detail: 'Ocorreu um erro inesperado. Tente novamente mais tarde.',
        },
      },
    })
    renderPage()

    await chooseStudent(user)
    await user.type(screen.getByLabelText('DDD'), '33')
    await user.type(screen.getByLabelText('Número de telefone'), '999999999')
    await user.click(screen.getByRole('button', { name: 'Enviar' }))

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'O WhatsApp não confirmou o envio. Confira a conversa com o destinatário antes de tentar novamente para evitar envio duplicado.',
    )
  })

  it('shows a dash when there are no selectable report cards', async () => {
    vi.spyOn(
      reportCardServices,
      'getReportCardSelectionOptions',
    ).mockResolvedValue({ ...options, courses: [] })
    renderPage()

    await waitFor(() => {
      expect(screen.getByLabelText('Curso')).toHaveValue('')
    })
    for (const label of ['Curso', 'Turma', 'Aluno']) {
      const select = screen.getByLabelText(label)
      expect(select.querySelector('option')?.textContent).toBe('-')
      expect(select).toBeDisabled()
    }
  })

  it('clears the result five seconds after it appears', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime })
    vi.spyOn(
      reportCardServices,
      'getReportCardSelectionOptions',
    ).mockResolvedValue(options)
    vi.spyOn(reportCardServices, 'sendReportCard').mockResolvedValue(undefined)
    renderPage()

    await chooseStudent(user)
    await user.type(screen.getByLabelText('DDD'), '33')
    await user.type(screen.getByLabelText('Número de telefone'), '999999999')
    await user.click(screen.getByRole('button', { name: 'Enviar' }))
    expect(await screen.findByRole('status')).toBeInTheDocument()

    await act(async () => {
      vi.advanceTimersByTime(5000)
    })
    expect(screen.queryByRole('status')).not.toBeInTheDocument()
  })
})
