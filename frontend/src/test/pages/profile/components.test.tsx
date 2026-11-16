import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import {
  deleteWhatsAppRegistration,
  getWhatsAppStatus,
  pingWhatsApp,
  requestWhatsAppPairing,
} from '@api/whatsapp'
import { InstitutionalWhatsAppCard } from '@pages/profile/components'

vi.mock('@api/whatsapp', () => ({
  getWhatsAppStatus: vi.fn(),
  requestWhatsAppPairing: vi.fn(),
  pingWhatsApp: vi.fn(),
  deleteWhatsAppRegistration: vi.fn(),
}))

const connectedStatus = {
  status: 'connected' as const,
  phone_number: '+5533998605771',
}

describe('InstitutionalWhatsAppCard', () => {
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
    vi.mocked(getWhatsAppStatus).mockReset()
    vi.mocked(requestWhatsAppPairing).mockReset()
    vi.mocked(pingWhatsApp).mockReset()
    vi.mocked(deleteWhatsAppRegistration).mockReset()
    vi.mocked(getWhatsAppStatus).mockResolvedValue({
      status: 'not_configured',
      phone_number: null,
    })
    vi.mocked(requestWhatsAppPairing).mockResolvedValue({
      code: 'AB12CD34',
      status: 'pairing',
    })
    vi.mocked(pingWhatsApp).mockResolvedValue(undefined)
    vi.mocked(deleteWhatsAppRegistration).mockResolvedValue(undefined)
  })

  afterEach(() => {
    cleanup()
    vi.restoreAllMocks()
  })

  it('registers a number and shows the pairing code', async () => {
    const user = userEvent.setup()
    vi.mocked(getWhatsAppStatus)
      .mockResolvedValueOnce({ status: 'not_configured', phone_number: null })
      .mockResolvedValueOnce({
        status: 'pairing',
        phone_number: '+5533998605771',
      })
    render(<InstitutionalWhatsAppCard />)

    expect(await screen.findByText('Não cadastrado')).toBeInTheDocument()
    fireEvent.change(screen.getByLabelText(/telefone institucional/i), {
      target: { value: '(33) 9 9860-5771' },
    })
    await user.click(screen.getByRole('button', { name: 'Cadastrar' }))

    expect(requestWhatsAppPairing).toHaveBeenCalledWith('+5533998605771')
    expect(await screen.findByLabelText('Código de pareamento')).toHaveValue(
      'AB12CD34',
    )
  })

  it('copies the pairing code when the field is clicked', async () => {
    const user = userEvent.setup()
    const writeText = vi.fn().mockResolvedValue(undefined)
    Object.defineProperty(navigator, 'clipboard', {
      configurable: true,
      value: { writeText },
    })
    vi.mocked(getWhatsAppStatus)
      .mockResolvedValueOnce({ status: 'not_configured', phone_number: null })
      .mockResolvedValueOnce({
        status: 'pairing',
        phone_number: '+5533998605771',
      })
    render(<InstitutionalWhatsAppCard />)

    await screen.findByText('Não cadastrado')
    fireEvent.change(screen.getByLabelText(/telefone institucional/i), {
      target: { value: '(33) 9 9860-5771' },
    })
    await user.click(screen.getByRole('button', { name: 'Cadastrar' }))
    await user.click(await screen.findByLabelText('Código de pareamento'))

    expect(writeText).toHaveBeenCalledWith('AB12CD34')
    expect(await screen.findByText('Código copiado.')).toBeInTheDocument()
  })

  it('verifies the connection by sending a test message', async () => {
    const user = userEvent.setup()
    vi.mocked(getWhatsAppStatus).mockResolvedValue(connectedStatus)
    render(<InstitutionalWhatsAppCard />)

    expect(await screen.findByText('Conectado')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: /verificar/i }))

    expect(pingWhatsApp).toHaveBeenCalledTimes(1)
    expect(await screen.findByText(/Conexão funcionando/)).toBeInTheDocument()
  })

  it('unlinks the current number before pairing a new one', async () => {
    const user = userEvent.setup()
    vi.mocked(getWhatsAppStatus)
      .mockResolvedValueOnce(connectedStatus)
      .mockResolvedValueOnce({
        status: 'pairing',
        phone_number: '+5531999990000',
      })
    render(<InstitutionalWhatsAppCard />)

    await screen.findByText('Conectado')
    await user.click(screen.getByRole('button', { name: 'Alterar' }))
    const dialog = screen.getByRole('dialog', {
      name: 'Alterar número institucional?',
    })
    fireEvent.change(
      within(dialog).getByLabelText(/novo telefone institucional/i),
      { target: { value: '(31) 9 9999-0000' } },
    )
    await user.click(
      within(dialog).getByRole('button', { name: 'Alterar número' }),
    )

    await waitFor(() =>
      expect(deleteWhatsAppRegistration).toHaveBeenCalledTimes(1),
    )
    expect(requestWhatsAppPairing).toHaveBeenCalledWith('+5531999990000')
    expect(await screen.findByLabelText('Código de pareamento')).toHaveValue(
      'AB12CD34',
    )
  })

  it('removes the institutional number after confirmation', async () => {
    const user = userEvent.setup()
    vi.mocked(getWhatsAppStatus)
      .mockResolvedValueOnce(connectedStatus)
      .mockResolvedValueOnce({ status: 'not_configured', phone_number: null })
    render(<InstitutionalWhatsAppCard />)

    await screen.findByText('Conectado')
    await user.click(screen.getByRole('button', { name: /apagar número/i }))
    const dialog = screen.getByRole('dialog', {
      name: 'Apagar o número institucional?',
    })
    await user.click(
      within(dialog).getByRole('button', { name: 'Apagar número' }),
    )

    expect(deleteWhatsAppRegistration).toHaveBeenCalledTimes(1)
    expect(await screen.findByText('Não cadastrado')).toBeInTheDocument()
    expect(
      await screen.findByText('Número institucional removido.'),
    ).toBeInTheDocument()
  })
})
