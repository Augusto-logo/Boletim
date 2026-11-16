import { useEffect, useState, type SubmitEvent } from 'react'
import {
  CalendarDays,
  CheckCircle2,
  LoaderCircle,
  Save,
  ShieldCheck,
} from 'lucide-react'

import { useAuth } from '@/auth/AuthContext'
import {
  getCurrentAcademicPeriod,
  updateCurrentAcademicPeriod,
  type AcademicPeriod,
} from '@api/academicPeriod'
import { Button } from '@components/Button'
import { FeedbackMessage } from '@components/FeedbackMessage'
import { FieldError } from '@components/FieldError'
import { TextInput } from '@components/TextInput'
import { InstitutionalWhatsAppCard } from '@pages/profile/components'
import {
  changePassword,
  getProfile,
  updateProfile,
} from '@pages/profile/services'
import type { Profile, ProfileField } from '@pages/profile/types'
import {
  hasErrors,
  prepareProfileUpdate,
  toProfile,
  validatePassword,
  validateProfile,
} from '@pages/profile/utils'
import {
  errorMessage,
  fieldErrors as getFieldErrors,
  isApiProblem,
} from '@utils/errors'
import {
  formatBrazilPhone,
  phoneDigits,
  validateBrazilPhone,
} from '@utils/phoneUtils'

const emptyProfile: Profile = {
  display_name: '',
  username: '',
  phone_number: '',
}

const requiredMark = <span className="text-boletim-error">*</span>

export function ProfilePage() {
  const { user, refresh } = useAuth()
  const [profile, setProfile] = useState<Profile>(emptyProfile)
  const [savedProfile, setSavedProfile] = useState<Profile>(emptyProfile)
  const [profileErrors, setProfileErrors] = useState<Record<string, string>>({})
  const [passwordErrors, setPasswordErrors] = useState<Record<string, string>>(
    {},
  )
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [passwordMessage, setPasswordMessage] = useState('')
  const [passwordError, setPasswordError] = useState('')
  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [confirmation, setConfirmation] = useState('')
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [passwordBusy, setPasswordBusy] = useState(false)
  const [profileSubmitted, setProfileSubmitted] = useState(false)
  const [passwordSubmitted, setPasswordSubmitted] = useState(false)
  const [currentPeriod, setCurrentPeriod] = useState<AcademicPeriod | null>(
    null,
  )
  const [periodYear, setPeriodYear] = useState('')
  const [periodTerm, setPeriodTerm] = useState('1')
  const [periodLoading, setPeriodLoading] = useState(true)
  const [periodBusy, setPeriodBusy] = useState(false)
  const [periodMessage, setPeriodMessage] = useState('')
  const [periodError, setPeriodError] = useState('')
  const [periodLoadError, setPeriodLoadError] = useState('')

  useEffect(() => {
    getProfile()
      .then((data) => {
        const loaded = toProfile(data)
        setProfile(loaded)
        setSavedProfile(loaded)
      })
      .catch((failure: unknown) =>
        setError(errorMessage(failure, 'Não foi possível carregar o perfil.')),
      )
      .finally(() => setLoading(false))
  }, [])

  useEffect(() => {
    if (user?.role !== 'administrator') {
      setPeriodLoading(false)
      return
    }

    getCurrentAcademicPeriod()
      .then((period) => {
        setCurrentPeriod(period)
        setPeriodYear(period ? String(period.academic_year) : '')
        setPeriodTerm(period ? String(period.academic_term) : '1')
      })
      .catch(() =>
        setPeriodLoadError('Não foi possível carregar o período letivo.'),
      )
      .finally(() => setPeriodLoading(false))
  }, [user?.role])

  const phoneError = validateBrazilPhone(profile.phone_number)
  const usernameReadOnly = Boolean(user?.is_super_user)
  const clientProfileErrors = validateProfile(profile, {
    usernameReadOnly,
    phoneError,
  })
  const profileValid = !hasErrors(clientProfileErrors)
  const profileDirty =
    profile.display_name !== savedProfile.display_name ||
    (!usernameReadOnly && profile.username !== savedProfile.username) ||
    phoneDigits(profile.phone_number) !== phoneDigits(savedProfile.phone_number)
  const clientPasswordErrors = validatePassword(
    currentPassword,
    newPassword,
    confirmation,
  )
  const passwordValid = !hasErrors(clientPasswordErrors)
  const displayedNameError = profileSubmitted
    ? profileErrors.name || clientProfileErrors.display_name
    : ''
  const displayedUsernameError = profileSubmitted
    ? profileErrors.username || clientProfileErrors.username
    : ''
  const displayedPhoneError = profileSubmitted
    ? profileErrors.phone_number || clientProfileErrors.phone_number
    : ''
  const displayedConfirmationError = passwordSubmitted
    ? passwordErrors.confirmation || clientPasswordErrors.confirmation
    : ''
  const displayedCurrentPasswordError = passwordSubmitted
    ? passwordErrors.current_password || clientPasswordErrors.current_password
    : ''
  const newPasswordError = passwordSubmitted
    ? passwordErrors.new_password || clientPasswordErrors.new_password
    : ''

  function changeProfileField(field: ProfileField, value: string) {
    if (field === 'username' && usernameReadOnly) return
    setProfile((current) => ({ ...current, [field]: value }))
    const errorField = field === 'display_name' ? 'name' : field
    setProfileErrors((current) => {
      const next = { ...current }
      delete next[errorField]
      return next
    })
    setMessage('')
    setError('')
  }

  function changePasswordField(field: string, value: string) {
    if (field === 'current_password') {
      setCurrentPassword(value)
    } else if (field === 'new_password') {
      setNewPassword(value)
    } else {
      setConfirmation(value)
    }
    setPasswordErrors((current) => {
      const next = { ...current }
      delete next[field]
      return next
    })
    setPasswordError('')
    setPasswordMessage('')
  }

  async function submitProfile(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    setProfileSubmitted(true)
    if (busy) return
    const validationErrors = validateProfile(profile, {
      usernameReadOnly,
      phoneError,
    })
    if (hasErrors(validationErrors) || !profileDirty) return
    setBusy(true)
    setError('')
    setMessage('')
    setProfileErrors({})
    try {
      const data = await updateProfile(
        prepareProfileUpdate(profile, !usernameReadOnly),
      )
      const updated = toProfile(data)
      setProfile(updated)
      setSavedProfile(updated)
      setMessage('Dados do perfil alterados com sucesso.')
      try {
        await refresh()
      } catch {
        // Profile values were saved; refreshing only synchronizes local auth state.
      }
    } catch (failure) {
      const errors = getFieldErrors(failure)
      setProfileErrors(errors)
      setError(
        isApiProblem(failure) && Object.keys(errors).length
          ? ''
          : errorMessage(failure, 'Não foi possível salvar o perfil.'),
      )
    } finally {
      setBusy(false)
    }
  }

  async function submitPassword(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    setPasswordSubmitted(true)
    if (passwordBusy) return
    const validationErrors = validatePassword(
      currentPassword,
      newPassword,
      confirmation,
    )
    if (hasErrors(validationErrors)) return
    setPasswordBusy(true)
    setPasswordError('')
    setPasswordMessage('')
    setPasswordErrors({})
    try {
      await changePassword({
        current_password: currentPassword,
        new_password: newPassword,
        confirmation,
      })
      setCurrentPassword('')
      setNewPassword('')
      setConfirmation('')
      setPasswordSubmitted(false)
      setPasswordErrors({})
      setPasswordMessage('Senha alterada com sucesso.')
      try {
        await refresh()
      } catch {
        // A senha foi alterada com sucesso; refresh only updates local account state.
      }
    } catch (failure) {
      const errors = getFieldErrors(failure)
      setPasswordErrors(errors)
      setPasswordError(
        isApiProblem(failure) && Object.keys(errors).length
          ? ''
          : errorMessage(failure, 'Não foi possível alterar a senha.'),
      )
    } finally {
      setPasswordBusy(false)
    }
  }

  async function submitCurrentPeriod(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    if (periodBusy) return
    const year = Number(periodYear)
    const term = Number(periodTerm)
    if (!Number.isInteger(year) || year <= 0 || ![1, 2, 3].includes(term)) {
      setPeriodError('Informe um ano válido e um período entre 1 e 3.')
      setPeriodMessage('')
      return
    }
    setPeriodBusy(true)
    setPeriodError('')
    setPeriodMessage('')
    try {
      const saved = await updateCurrentAcademicPeriod({
        academic_year: year,
        academic_term: term,
      })
      setCurrentPeriod(saved)
      setPeriodYear(String(saved.academic_year))
      setPeriodTerm(String(saved.academic_term))
      setPeriodMessage('Período letivo corrente atualizado com sucesso.')
    } catch (failure) {
      setPeriodError(
        errorMessage(failure, 'Não foi possível salvar o período letivo.'),
      )
    } finally {
      setPeriodBusy(false)
    }
  }

  function fieldClass(field: ProfileField | string) {
    const errorField = field === 'display_name' ? 'name' : field
    const hasError =
      profileErrors[errorField] ||
      passwordErrors[field as 'current_password' | 'new_password']
    return `mt-[7px] text-sm ${hasError ? 'border-boletim-error focus:border-boletim-error focus:ring-boletim-error/10' : ''}`
  }

  return (
    <div className="mx-auto max-w-190">
      <div className="mb-7 flex items-end justify-between gap-6 max-[620px]:mb-5 max-[620px]:flex-col max-[620px]:items-start">
        <div>
          <span className="text-[10px] font-bold tracking-[1.05px] text-[#7b8996]">
            CONFIGURAÇÕES
          </span>
          <h1 className="text-boletim-navy my-2 mb-1.5 text-[29px] font-bold tracking-[-0.8px] max-[620px]:text-[25px]">
            Meu perfil
          </h1>
          <p className="text-boletim-muted m-0 text-[13px] leading-[1.65]">
            Informações da conta e do número associado ao usuário.
          </p>
        </div>
      </div>
      {(message || error) && (
        <div className="mb-4" aria-live="polite">
          {message && (
            <FeedbackMessage variant="success">{message}</FeedbackMessage>
          )}
          {error && <FeedbackMessage variant="error">{error}</FeedbackMessage>}
        </div>
      )}
      <section className="border-boletim-border rounded-[11px] border bg-white p-[25px] shadow-[0_2px_6px_#23394a08] max-[620px]:p-[18px]">
        <h2 className="text-boletim-navy mb-5 text-sm font-bold">
          Informações da conta
        </h2>
        {loading ? (
          <div
            className="text-boletim-muted flex items-center gap-2 py-6 text-sm"
            role="status"
          >
            <LoaderCircle className="animate-spin" size={17} /> Carregando
            perfil…
          </div>
        ) : (
          <form
            className="flex flex-col gap-4"
            onSubmit={submitProfile}
            noValidate
          >
            <label className="flex flex-col gap-[2px] text-xs font-semibold text-[#465768]">
              <span>Nome de exibição {requiredMark}</span>
              <TextInput
                value={profile.display_name}
                onChange={(event) =>
                  changeProfileField('display_name', event.target.value)
                }
                className={fieldClass('display_name')}
                aria-invalid={Boolean(displayedNameError)}
                aria-describedby={
                  displayedNameError ? 'display-name-error' : undefined
                }
                maxLength={255}
                required
              />
              {displayedNameError ? (
                <FieldError id="display-name-error">
                  {displayedNameError}
                </FieldError>
              ) : null}
            </label>
            <label className="flex flex-col gap-[2px] text-xs font-semibold text-[#465768]">
              <span>Username {requiredMark}</span>
              <TextInput
                value={profile.username}
                onChange={(event) =>
                  changeProfileField('username', event.target.value)
                }
                className={fieldClass('username')}
                aria-invalid={Boolean(displayedUsernameError)}
                aria-describedby={
                  displayedUsernameError ? 'username-error' : undefined
                }
                maxLength={100}
                required
                readOnly={usernameReadOnly}
                aria-readonly={usernameReadOnly}
              />
              {displayedUsernameError ? (
                <FieldError id="username-error">
                  {displayedUsernameError}
                </FieldError>
              ) : null}
            </label>
            <label className="flex flex-col gap-[2px] text-xs font-semibold text-[#465768]">
              Número do usuário (WhatsApp)
              <TextInput
                type="tel"
                inputMode="numeric"
                autoComplete="tel-national"
                value={profile.phone_number}
                onChange={(event) =>
                  changeProfileField(
                    'phone_number',
                    formatBrazilPhone(event.target.value),
                  )
                }
                className={fieldClass('phone_number')}
                aria-invalid={Boolean(displayedPhoneError)}
                aria-describedby={
                  displayedPhoneError ? 'phone-error' : 'phone-help'
                }
                placeholder="(33) 9 9860-5771"
                maxLength={17}
              />
              {displayedPhoneError ? (
                <FieldError id="phone-error">{displayedPhoneError}</FieldError>
              ) : (
                <small
                  id="phone-help"
                  className="mt-1 text-[11px] font-normal text-[#81909b]"
                >
                  Digite DDD e número.
                </small>
              )}
            </label>
            <div className="flex justify-end pt-1.5">
              <Button disabled={!profileValid || !profileDirty || busy}>
                {busy ? (
                  <LoaderCircle className="animate-spin" size={16} />
                ) : (
                  <Save size={16} />
                )}
                {busy ? 'Salvando…' : 'Salvar alterações'}
              </Button>
            </div>
          </form>
        )}
      </section>

      {user?.role === 'administrator' && <InstitutionalWhatsAppCard />}

      {user?.role === 'administrator' && (
        <section className="border-boletim-border mt-5 rounded-[11px] border bg-white p-[25px] shadow-[0_2px_6px_#23394a08] max-[620px]:p-[18px]">
          <div className="mb-2 flex items-center gap-2">
            <CalendarDays className="text-boletim-teal" size={18} />
            <h2 className="text-boletim-navy m-0 text-sm font-bold">
              Período letivo corrente
            </h2>
          </div>
          <p className="text-boletim-muted mb-5 text-xs/5">
            Esta configuração global define o ano e o período usados como padrão
            nas consultas.
            {currentPeriod &&
              ` Atual: ${currentPeriod.academic_year} / ${currentPeriod.academic_term}.`}
          </p>
          {periodLoadError && (
            <FeedbackMessage className="mb-4" variant="error">
              {periodLoadError}
            </FeedbackMessage>
          )}
          {periodMessage && (
            <FeedbackMessage className="mb-4" variant="success">
              {periodMessage}
            </FeedbackMessage>
          )}
          {periodError && (
            <FeedbackMessage className="mb-4" variant="error">
              {periodError}
            </FeedbackMessage>
          )}
          {periodLoading ? (
            <div
              className="text-boletim-muted flex items-center gap-2 py-3 text-sm"
              role="status"
            >
              <LoaderCircle className="animate-spin" size={17} /> Carregando
              período…
            </div>
          ) : (
            <form
              className="flex flex-wrap items-end gap-4"
              onSubmit={submitCurrentPeriod}
            >
              <label className="flex min-w-36 flex-col gap-[7px] text-xs font-semibold text-[#465768]">
                Ano letivo
                <TextInput
                  type="number"
                  min={1}
                  step={1}
                  value={periodYear}
                  onChange={(event) => setPeriodYear(event.target.value)}
                  disabled={periodBusy || Boolean(periodLoadError)}
                  required
                />
              </label>
              <label className="flex min-w-36 flex-col gap-[7px] text-xs font-semibold text-[#465768]">
                Período
                <select
                  className="border-boletim-border bg-boletim-surface text-boletim-text h-10 rounded-md border px-3 text-xs disabled:cursor-not-allowed disabled:opacity-60"
                  value={periodTerm}
                  onChange={(event) => setPeriodTerm(event.target.value)}
                  disabled={periodBusy || Boolean(periodLoadError)}
                >
                  <option value="1">1º período</option>
                  <option value="2">2º período</option>
                  <option value="3">3º período</option>
                </select>
              </label>
              <Button disabled={periodBusy || Boolean(periodLoadError)}>
                {periodBusy ? (
                  <LoaderCircle className="animate-spin" size={16} />
                ) : (
                  <Save size={16} />
                )}
                {periodBusy ? 'Salvando…' : 'Salvar período'}
              </Button>
            </form>
          )}
        </section>
      )}

      <section className="border-boletim-border mt-5 rounded-[11px] border bg-white p-[25px] shadow-[0_2px_6px_#23394a08] max-[620px]:p-[18px]">
        <div className="mb-5 flex items-center gap-2">
          <ShieldCheck className="text-boletim-teal" size={18} />
          <h2 className="text-boletim-navy m-0 text-sm font-bold">
            Segurança da conta
          </h2>
        </div>
        <p className="text-boletim-muted -mt-2 mb-5 text-xs/5">
          Escolha uma senha com pelo menos 9 caracteres.
        </p>
        {passwordMessage && (
          <FeedbackMessage className="mb-4" variant="success">
            {passwordMessage}
          </FeedbackMessage>
        )}
        {passwordError && (
          <FeedbackMessage className="mb-4" variant="error">
            {passwordError}
          </FeedbackMessage>
        )}
        <form
          className="flex flex-col gap-4"
          onSubmit={submitPassword}
          noValidate
        >
          <label className="flex flex-col gap-[2px] text-xs font-semibold text-[#465768]">
            <span>Senha atual {requiredMark}</span>
            <TextInput
              type="password"
              autoComplete="current-password"
              value={currentPassword}
              onChange={(event) =>
                changePasswordField('current_password', event.target.value)
              }
              className={fieldClass('current_password')}
              aria-describedby={
                displayedCurrentPasswordError
                  ? 'current-password-error'
                  : undefined
              }
              aria-invalid={Boolean(displayedCurrentPasswordError)}
              required
            />
            {displayedCurrentPasswordError ? (
              <FieldError id="current-password-error">
                {displayedCurrentPasswordError}
              </FieldError>
            ) : null}
          </label>
          <label className="flex flex-col gap-[2px] text-xs font-semibold text-[#465768]">
            <span>Nova senha {requiredMark}</span>
            <TextInput
              type="password"
              autoComplete="new-password"
              value={newPassword}
              onChange={(event) =>
                changePasswordField('new_password', event.target.value)
              }
              className={fieldClass('new_password')}
              aria-invalid={Boolean(newPasswordError)}
              aria-describedby={
                newPasswordError ? 'new-password-error' : undefined
              }
              maxLength={1024}
              required
            />
            {newPasswordError && (
              <FieldError id="new-password-error">
                {newPasswordError}
              </FieldError>
            )}
          </label>
          <label className="flex flex-col gap-[2px] text-xs font-semibold text-[#465768]">
            <span>Confirme a nova senha {requiredMark}</span>
            <TextInput
              type="password"
              autoComplete="new-password"
              value={confirmation}
              onChange={(event) =>
                changePasswordField('confirmation', event.target.value)
              }
              aria-invalid={Boolean(displayedConfirmationError)}
              aria-describedby={
                displayedConfirmationError ? 'confirmation-error' : undefined
              }
              className={fieldClass('confirmation')}
              maxLength={1024}
              required
            />
            {displayedConfirmationError && (
              <FieldError id="confirmation-error">
                {displayedConfirmationError}
              </FieldError>
            )}
          </label>
          <div className="flex justify-end pt-1.5">
            <Button disabled={!passwordValid || passwordBusy}>
              {passwordBusy ? (
                <LoaderCircle className="animate-spin" size={16} />
              ) : (
                <CheckCircle2 size={16} />
              )}
              {passwordBusy ? 'Atualizando…' : 'Atualizar senha'}
            </Button>
          </div>
        </form>
      </section>
    </div>
  )
}
