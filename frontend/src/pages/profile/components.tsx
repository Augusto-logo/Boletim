import {
  useCallback,
  useEffect,
  useRef,
  useState,
  type SubmitEvent,
} from 'react'
import {
  Check,
  Copy,
  LoaderCircle,
  MessageCircle,
  Trash2,
  Wifi,
} from 'lucide-react'

import {
  deleteWhatsAppRegistration,
  getWhatsAppStatus,
  pingWhatsApp,
  requestWhatsAppPairing,
  type WhatsAppConnectionStatus,
  type WhatsAppStatusResponse,
} from '@api/whatsapp'
import { Button } from '@components/Button'
import { FeedbackMessage } from '@components/FeedbackMessage'
import { FieldError } from '@components/FieldError'
import { TextInput } from '@components/TextInput'
import { apiProblem, errorMessage } from '@utils/errors'
import {
  formatBrazilPhone,
  phoneDigits,
  validateBrazilPhone,
} from '@utils/phoneUtils'

const statusLabels: Record<WhatsAppConnectionStatus, string> = {
  not_configured: 'Não cadastrado',
  pairing: 'Pareando',
  connected: 'Conectado',
  disconnected: 'Desconectado',
}

const statusClasses: Record<WhatsAppConnectionStatus, string> = {
  not_configured: 'bg-[#f0f4f6] text-[#5e6b79]',
  pairing: 'bg-[#fff9eb] text-[#765918]',
  connected: 'bg-[#edf8f1] text-[#2d7752]',
  disconnected: 'bg-[#fff0ef] text-[#a43e3e]',
}

export function InstitutionalWhatsAppCard() {
  const [connection, setConnection] = useState<WhatsAppStatusResponse | null>(
    null,
  )
  const [loading, setLoading] = useState(true)
  const [loadError, setLoadError] = useState('')
  const [phoneInput, setPhoneInput] = useState('')
  const [submitted, setSubmitted] = useState(false)
  const [pairingCode, setPairingCode] = useState<string | null>(null)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState<
    'pairing' | 'verify' | 'alter' | 'delete' | null
  >(null)
  const [alterOpen, setAlterOpen] = useState(false)
  const [alterError, setAlterError] = useState('')
  const [deleteOpen, setDeleteOpen] = useState(false)
  const [deleteError, setDeleteError] = useState('')

  const loadStatus = useCallback(async (showLoading: boolean) => {
    if (showLoading) setLoading(true)
    try {
      setConnection(await getWhatsAppStatus())
      setLoadError('')
    } catch (failure) {
      setLoadError(
        errorMessage(
          failure,
          'Não foi possível carregar o WhatsApp institucional.',
        ),
      )
    } finally {
      if (showLoading) setLoading(false)
    }
  }, [])

  useEffect(() => {
    void loadStatus(true)
  }, [loadStatus])

  const status = connection?.status ?? 'not_configured'
  const registered = connection !== null && status !== 'not_configured'
  const phoneError = submitted ? validateBrazilPhone(phoneInput) : ''
  const displayedPhone = registered
    ? formatBrazilPhone(connection?.phone_number ?? '')
    : phoneInput
  const activePairingCode = status === 'pairing' ? pairingCode : null

  function changePhone(value: string) {
    setPhoneInput(formatBrazilPhone(value))
    setSubmitted(false)
    setMessage('')
    setError('')
  }

  async function submitRegistration(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    if (registered) return
    setSubmitted(true)
    if (busy) return
    if (validateBrazilPhone(phoneInput)) return
    setBusy('pairing')
    setMessage('')
    setError('')
    try {
      const pairing = await requestWhatsAppPairing(
        `+55${phoneDigits(phoneInput)}`,
      )
      setPairingCode(pairing.code)
      await loadStatus(false)
      setMessage(
        'Código de pareamento gerado. Digite-o no WhatsApp e clique em “Verificar”.',
      )
    } catch (failure) {
      setError(errorMessage(failure, 'Não foi possível iniciar o pareamento.'))
    } finally {
      setBusy(null)
    }
  }

  async function verify() {
    if (busy) return
    setBusy('verify')
    setMessage('')
    setError('')
    try {
      await pingWhatsApp()
      setMessage(
        'Conexão funcionando. Uma mensagem de teste foi enviada ao número institucional.',
      )
    } catch (failure) {
      setError(
        apiProblem(failure)?.status === 503
          ? 'O WhatsApp não está conectado.'
          : 'Não foi possível enviar o teste.',
      )
    } finally {
      await loadStatus(false)
      setBusy(null)
    }
  }

  async function confirmAlter(phoneNumber: string) {
    setBusy('alter')
    setAlterError('')
    setMessage('')
    setError('')
    try {
      await deleteWhatsAppRegistration()
    } catch (failure) {
      setAlterError(
        errorMessage(failure, 'Não foi possível desvincular o número atual.'),
      )
      setBusy(null)
      return
    }
    try {
      const pairing = await requestWhatsAppPairing(phoneNumber)
      setPairingCode(pairing.code)
      setAlterOpen(false)
      setMessage(
        'Número anterior desvinculado. Digite o novo código no WhatsApp e clique em “Verificar”.',
      )
    } catch {
      setAlterOpen(false)
      setPairingCode(null)
      setError(
        'O número anterior foi removido, mas não foi possível iniciar o novo pareamento. Cadastre o número novamente.',
      )
    } finally {
      await loadStatus(false)
      setBusy(null)
    }
  }

  async function confirmDelete() {
    setBusy('delete')
    setDeleteError('')
    setMessage('')
    setError('')
    try {
      await deleteWhatsAppRegistration()
      setPairingCode(null)
      setDeleteOpen(false)
      setMessage('Número institucional removido.')
      await loadStatus(false)
    } catch (failure) {
      setDeleteError(
        errorMessage(
          failure,
          'Não foi possível remover o número institucional.',
        ),
      )
    } finally {
      setBusy(null)
    }
  }

  return (
    <section className="border-boletim-border mt-5 rounded-[11px] border bg-white p-[25px] shadow-[0_2px_6px_#23394a08] max-[620px]:p-[18px]">
      <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <MessageCircle className="text-boletim-teal" size={18} />
          <h2 className="text-boletim-navy m-0 text-sm font-bold">
            WhatsApp institucional
          </h2>
        </div>
        {!loading && (
          <span
            className={`rounded-full px-[9px] py-[3px] text-[10px] font-bold tracking-[0.4px] uppercase ${statusClasses[status]}`}
          >
            {statusLabels[status]}
          </span>
        )}
      </div>
      <p className="text-boletim-muted mb-5 text-xs/5">
        Número remetente usado para enviar os boletins pelo WhatsApp. Apenas
        Administradores podem configurá-lo.
      </p>

      {loading ? (
        <div
          className="text-boletim-muted flex items-center gap-2 py-6 text-sm"
          role="status"
        >
          <LoaderCircle className="animate-spin" size={17} /> Carregando
          WhatsApp institucional…
        </div>
      ) : loadError ? (
        <div className="flex flex-col items-start gap-3">
          <FeedbackMessage variant="error">{loadError}</FeedbackMessage>
          <Button
            type="button"
            variant="secondary"
            onClick={() => void loadStatus(true)}
          >
            Tentar novamente
          </Button>
        </div>
      ) : (
        <>
          {status === 'disconnected' && (
            <FeedbackMessage className="mb-4" variant="error">
              O WhatsApp institucional está desconectado; os envios não
              funcionarão até a conexão ser restabelecida.
            </FeedbackMessage>
          )}
          {(message || error) && (
            <div className="mb-4" aria-live="polite">
              {message && (
                <FeedbackMessage variant="success">{message}</FeedbackMessage>
              )}
              {error && (
                <FeedbackMessage variant="error">{error}</FeedbackMessage>
              )}
            </div>
          )}

          <div
            className={
              activePairingCode
                ? 'grid items-start gap-5 lg:grid-cols-2'
                : 'grid items-start gap-5'
            }
          >
            <form
              className="flex flex-col gap-4"
              onSubmit={submitRegistration}
              noValidate
            >
              <label className="flex flex-col gap-[2px] text-xs font-semibold text-[#465768]">
                Telefone institucional
                <TextInput
                  type="tel"
                  inputMode="numeric"
                  autoComplete="tel-national"
                  value={displayedPhone}
                  onChange={(event) => changePhone(event.target.value)}
                  readOnly={registered}
                  aria-readonly={registered}
                  aria-invalid={Boolean(phoneError)}
                  aria-describedby={
                    phoneError
                      ? 'institutional-phone-error'
                      : 'institutional-help'
                  }
                  placeholder="(33) 9 9860-5771"
                  maxLength={17}
                />
                {phoneError ? (
                  <FieldError id="institutional-phone-error">
                    {phoneError}
                  </FieldError>
                ) : (
                  <small
                    id="institutional-help"
                    className="mt-1 text-[11px] font-normal text-[#81909b]"
                  >
                    Digite DDD e número.
                  </small>
                )}
              </label>

              <div className="flex flex-wrap gap-[9px]">
                {!registered && (
                  <Button disabled={busy !== null}>
                    {busy === 'pairing' ? (
                      <LoaderCircle className="animate-spin" size={16} />
                    ) : null}
                    {busy === 'pairing' ? 'Cadastrando…' : 'Cadastrar'}
                  </Button>
                )}
                {registered && (
                  <Button
                    type="button"
                    variant="secondary"
                    onClick={() => {
                      setAlterError('')
                      setAlterOpen(true)
                    }}
                    disabled={busy !== null}
                  >
                    Alterar
                  </Button>
                )}
                <Button
                  type="button"
                  variant="secondary"
                  onClick={() => void verify()}
                  disabled={!registered || busy !== null}
                >
                  {busy === 'verify' ? (
                    <LoaderCircle className="animate-spin" size={16} />
                  ) : (
                    <Wifi size={16} />
                  )}
                  {busy === 'verify' ? 'Verificando…' : 'Verificar'}
                </Button>
                {registered && (
                  <Button
                    type="button"
                    variant="secondary"
                    className="text-boletim-error"
                    onClick={() => {
                      setDeleteError('')
                      setDeleteOpen(true)
                    }}
                    disabled={busy !== null}
                  >
                    <Trash2 size={16} /> Apagar número
                  </Button>
                )}
              </div>
            </form>

            {activePairingCode && <PairingCodeField code={activePairingCode} />}
          </div>
        </>
      )}

      {alterOpen && (
        <AlterInstitutionalPhoneDialog
          busy={busy === 'alter'}
          error={alterError}
          onConfirm={(phoneNumber) => void confirmAlter(phoneNumber)}
          onCancel={() => {
            if (busy === 'alter') return
            setAlterOpen(false)
            setAlterError('')
          }}
        />
      )}
      {deleteOpen && (
        <DeleteInstitutionalPhoneDialog
          pairing={status === 'pairing'}
          busy={busy === 'delete'}
          error={deleteError}
          onConfirm={() => void confirmDelete()}
          onCancel={() => {
            if (busy === 'delete') return
            setDeleteOpen(false)
            setDeleteError('')
          }}
        />
      )}
    </section>
  )
}

function PairingCodeField({ code }: { code: string }) {
  const [copied, setCopied] = useState(false)
  const [copyError, setCopyError] = useState('')

  async function copyCode() {
    try {
      await navigator.clipboard.writeText(code)
      setCopied(true)
      setCopyError('')
      window.setTimeout(() => setCopied(false), 2000)
    } catch {
      setCopyError('Não foi possível copiar. Selecione o código manualmente.')
    }
  }

  return (
    <div className="rounded-md border border-[#d9e4ea] bg-[#f8fbfc] p-4">
      <p className="text-boletim-navy m-0 text-xs font-semibold">
        Código de pareamento
      </p>
      <p className="text-boletim-muted mt-1 mb-3 text-[11px]/5">
        No WhatsApp do celular, abra: Dispositivos conectados {'>'} Conectar
        dispositivo {'>'} conectar com número de telefone {'>'} digite o código
        abaixo. Ele expira em cerca de dois minutos.
      </p>
      <div className="flex gap-2">
        <TextInput
          readOnly
          value={code}
          onClick={() => void copyCode()}
          aria-label="Código de pareamento"
          className="cursor-copy font-mono tracking-[1px]"
        />
        <Button
          type="button"
          variant="secondary"
          onClick={() => void copyCode()}
          aria-label="Copiar código"
          title="Copiar código"
        >
          {copied ? <Check size={16} /> : <Copy size={16} />}
        </Button>
      </div>
      {copied && (
        <small className="mt-2 block text-[11px] text-[#2d7752]" role="status">
          Código copiado.
        </small>
      )}
      {copyError && (
        <small className="mt-2 block text-[11px] text-[#a43e3e]" role="alert">
          {copyError}
        </small>
      )}
    </div>
  )
}

type AlterInstitutionalPhoneDialogProps = {
  busy: boolean
  error: string
  onConfirm: (phoneNumber: string) => void
  onCancel: () => void
}

function AlterInstitutionalPhoneDialog({
  busy,
  error,
  onConfirm,
  onCancel,
}: AlterInstitutionalPhoneDialogProps) {
  const dialogRef = useRef<HTMLDialogElement>(null)
  const [phone, setPhone] = useState('')
  const [submitted, setSubmitted] = useState(false)
  const phoneError = submitted ? validateBrazilPhone(phone) : ''

  useEffect(() => {
    const dialog = dialogRef.current
    if (!dialog) return
    dialog.showModal()
    return () => dialog.close()
  }, [])

  function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    setSubmitted(true)
    if (validateBrazilPhone(phone)) return
    onConfirm(`+55${phoneDigits(phone)}`)
  }

  return (
    <dialog
      ref={dialogRef}
      aria-labelledby="alter-institutional-phone-title"
      aria-describedby="alter-institutional-phone-description"
      onCancel={(event) => {
        event.preventDefault()
        onCancel()
      }}
      onClick={(event) => {
        if (event.target === event.currentTarget) onCancel()
      }}
      className="border-boletim-border bg-boletim-surface backdrop:bg-boletim-text/45 m-auto max-h-[calc(100dvh-2rem)] w-[min(520px,calc(100vw-2rem))] overflow-y-auto rounded-[11px] border p-0 shadow-xl"
    >
      <form
        className="p-[25px] max-[620px]:p-[18px]"
        onSubmit={submit}
        noValidate
      >
        <div className="mb-4 flex items-center gap-3">
          <span className="grid size-[37px] place-items-center rounded-[9px] bg-[#fff9eb] text-[#765918]">
            <MessageCircle size={18} />
          </span>
          <div>
            <h2 id="alter-institutional-phone-title">
              Alterar número institucional?
            </h2>
            <p
              id="alter-institutional-phone-description"
              className="text-boletim-muted m-0 text-[11px]/5"
            >
              O número atual será desvinculado e deixará de enviar boletins. Se
              o novo pareamento falhar, será necessário cadastrar outro número.
            </p>
          </div>
        </div>
        <label className="flex flex-col gap-[2px] text-xs font-semibold text-[#465768]">
          Novo telefone institucional
          <TextInput
            type="tel"
            inputMode="numeric"
            autoComplete="tel-national"
            value={phone}
            onChange={(event) => {
              setPhone(formatBrazilPhone(event.target.value))
              setSubmitted(false)
            }}
            aria-invalid={Boolean(phoneError)}
            aria-describedby={
              phoneError ? 'alter-institutional-phone-error' : undefined
            }
            placeholder="(33) 9 9860-5771"
            maxLength={17}
            required
          />
          {phoneError && (
            <FieldError id="alter-institutional-phone-error">
              {phoneError}
            </FieldError>
          )}
        </label>
        {error && (
          <FeedbackMessage className="mt-4" variant="error">
            {error}
          </FeedbackMessage>
        )}
        <div className="flex justify-end gap-[9px] pt-4">
          <Button
            variant="secondary"
            type="button"
            onClick={onCancel}
            disabled={busy}
          >
            Cancelar
          </Button>
          <Button type="submit" disabled={busy}>
            {busy ? <LoaderCircle className="animate-spin" size={16} /> : null}
            {busy ? 'Alterando…' : 'Alterar número'}
          </Button>
        </div>
      </form>
    </dialog>
  )
}

type DeleteInstitutionalPhoneDialogProps = {
  pairing: boolean
  busy: boolean
  error: string
  onConfirm: () => void
  onCancel: () => void
}

function DeleteInstitutionalPhoneDialog({
  pairing,
  busy,
  error,
  onConfirm,
  onCancel,
}: DeleteInstitutionalPhoneDialogProps) {
  const dialogRef = useRef<HTMLDialogElement>(null)

  useEffect(() => {
    const dialog = dialogRef.current
    if (!dialog) return
    dialog.showModal()
    return () => dialog.close()
  }, [])

  return (
    <dialog
      ref={dialogRef}
      aria-labelledby="delete-institutional-phone-title"
      aria-describedby="delete-institutional-phone-description"
      onCancel={(event) => {
        event.preventDefault()
        onCancel()
      }}
      onClick={(event) => {
        if (event.target === event.currentTarget) onCancel()
      }}
      className="border-boletim-border bg-boletim-surface backdrop:bg-boletim-text/45 m-auto max-h-[calc(100dvh-2rem)] w-[min(520px,calc(100vw-2rem))] overflow-y-auto rounded-[11px] border p-0 shadow-xl"
    >
      <section className="p-[25px] max-[620px]:p-[18px]">
        <div className="mb-4 flex items-center gap-3">
          <span className="grid size-[37px] place-items-center rounded-[9px] bg-red-50 text-red-700">
            <Trash2 size={18} />
          </span>
          <div>
            <h2 id="delete-institutional-phone-title">
              {pairing
                ? 'Cancelar o pareamento?'
                : 'Apagar o número institucional?'}
            </h2>
            <p
              id="delete-institutional-phone-description"
              className="text-boletim-muted m-0 text-[11px]/5"
            >
              {pairing
                ? 'A tentativa de pareamento será cancelada e o código deixará de ser válido.'
                : 'A conta será desvinculada e as credenciais locais serão apagadas. Os envios ficarão indisponíveis até um novo pareamento. Se a sessão estiver desconectada, o dispositivo pode continuar listado no WhatsApp até ser removido no aparelho.'}
            </p>
          </div>
        </div>
        {error && <FeedbackMessage variant="error">{error}</FeedbackMessage>}
        <div className="flex justify-end gap-[9px] pt-4">
          <Button
            variant="secondary"
            type="button"
            onClick={onCancel}
            disabled={busy}
          >
            Cancelar
          </Button>
          <Button
            type="button"
            disabled={busy}
            className="border-red-700 bg-red-700 hover:bg-red-800"
            onClick={onConfirm}
          >
            {busy
              ? 'Apagando…'
              : pairing
                ? 'Cancelar pareamento'
                : 'Apagar número'}
          </Button>
        </div>
      </section>
    </dialog>
  )
}
