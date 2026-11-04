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

function makeUser(phone_number: string | null = '+5533999999999'): User {
  return {
    id: 3,
    username: 'professor',
    display_name: 'Professora Ana',
    role: 'professor',
    must_change_password: false,
    is_active: true,
    phone_number,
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

  it('sends to the profile number when the responsible phone is empty', async () => {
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
    await user.click(screen.getByRole('button', { name: 'Enviar para mim' }))

    expect(send).toHaveBeenCalledWith(9, '5533999999999')
    expect(await screen.findByRole('status')).toHaveTextContent(
      'O WhatsApp aceitou o envio do boletim.',
    )
    expect(screen.getByLabelText('Aluno')).toHaveValue('')
    expect(screen.getByLabelText('Número de telefone')).toHaveValue('')
  })

  it('sends to the responsible and keeps the DDD after clearing', async () => {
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
    const sendButton = screen.getByRole('button', {
      name: 'Enviar para responsável',
    })
    expect(sendButton).toBeDisabled()
    await user.type(screen.getByLabelText('Número de telefone'), '99999999')
    expect(sendButton).toBeEnabled()
    await user.click(sendButton)

    expect(send).toHaveBeenCalledWith(9, '553399999999')
    expect(await screen.findByRole('status')).toBeInTheDocument()
    expect(screen.getByLabelText('DDD')).toHaveValue('33')
    expect(screen.getByLabelText('Número de telefone')).toHaveValue('')
    expect(screen.getByLabelText('Curso')).toHaveValue('')

    await user.click(screen.getByRole('button', { name: 'Limpar' }))
    expect(screen.getByLabelText('DDD')).toHaveValue('33')
    expect(screen.getByLabelText('Curso')).toHaveValue('')
  })

  it('explains when the profile has no phone number', async () => {
    const user = userEvent.setup()
    vi.spyOn(
      reportCardServices,
      'getReportCardSelectionOptions',
    ).mockResolvedValue(options)
    const send = vi.spyOn(reportCardServices, 'sendReportCard')
    renderPage(makeUser(null))

    await chooseStudent(user)
    await user.click(screen.getByRole('button', { name: 'Enviar para mim' }))

    expect(send).not.toHaveBeenCalled()
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Cadastre um número de WhatsApp no seu perfil para enviar para você.',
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
    await user.click(screen.getByRole('button', { name: 'Enviar para mim' }))
    expect(await screen.findByRole('status')).toBeInTheDocument()

    await act(async () => {
      vi.advanceTimersByTime(5000)
    })
    expect(screen.queryByRole('status')).not.toBeInTheDocument()
  })
})
