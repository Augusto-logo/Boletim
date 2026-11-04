import { useState, type SubmitEvent } from 'react'
import { useNavigate } from 'react-router-dom'

import { useAuth } from '@/auth/AuthContext'
import { setInitialPassword } from '@/auth/services'
import { Button } from '@components/Button'
import { FeedbackMessage } from '@components/FeedbackMessage'
import { FieldError } from '@components/FieldError'
import { TextInput } from '@components/TextInput'
import {
  errorMessage,
  fieldErrors as getFieldErrors,
  isApiProblem,
} from '@utils/errors'

type PasswordField = 'password' | 'confirmation'

export function SetPasswordPage() {
  const { refresh } = useAuth()
  const navigate = useNavigate()
  const [newPassword, setNewPassword] = useState('')
  const [confirmation, setConfirmation] = useState('')
  const [errors, setErrors] = useState<Partial<Record<PasswordField, string>>>(
    {},
  )
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  function changeField(field: PasswordField, value: string) {
    if (field === 'password') {
      setNewPassword(value)
    } else {
      setConfirmation(value)
    }
    setErrors((current) => {
      const next = { ...current }
      delete next[field]
      return next
    })
    setError('')
  }

  async function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    const clientErrors: Partial<Record<PasswordField, string>> = {}
    if (!newPassword) clientErrors.password = 'Informe a nova senha.'
    if (!confirmation) clientErrors.confirmation = 'Confirme a nova senha.'
    else if (newPassword !== confirmation)
      clientErrors.confirmation = 'As senhas não correspondem.'
    if (Object.keys(clientErrors).length) {
      setErrors(clientErrors)
      return
    }
    setErrors({})
    setBusy(true)
    try {
      await setInitialPassword(newPassword, confirmation)
      try {
        await refresh()
      } catch {
        // A senha foi definida; a atualização apenas sincroniza o estado local.
      }
      navigate('/dashboard')
    } catch (failure) {
      const apiErrors = getFieldErrors(failure)
      setErrors(apiErrors)
      setError(
        isApiProblem(failure) && Object.keys(apiErrors).length
          ? ''
          : errorMessage(failure, 'Não foi possível definir a senha.'),
      )
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className="bg-boletim-background grid min-h-screen place-items-center p-6">
      <section className="border-boletim-border w-[min(450px,100%)] rounded-xl border bg-white p-[34px] shadow-[0_8px_30px_#23394a0a] max-[620px]:p-[25px]">
        <h1 className="text-boletim-navy my-[10px] mb-[5px] text-2xl tracking-[-0.6px]">
          Defina sua senha
        </h1>
        <p className="text-boletim-muted mb-[23px] text-[13px] leading-[1.65]">
          Crie uma senha com pelo menos 9 caracteres para continuar.
        </p>
        <form className="mt-5 flex flex-col gap-4" onSubmit={submit} noValidate>
          <label className="flex flex-col gap-[7px] text-[11px] font-semibold text-[#465768]">
            Nova senha
            <TextInput
              aria-label="Nova senha"
              type="password"
              value={newPassword}
              onChange={(event) => changeField('password', event.target.value)}
              autoComplete="new-password"
              aria-invalid={Boolean(errors.password)}
              aria-describedby={errors.password ? 'password-error' : undefined}
              required
            />
            {errors.password && (
              <FieldError id="password-error">{errors.password}</FieldError>
            )}
          </label>
          <label className="flex flex-col gap-[7px] text-[11px] font-semibold text-[#465768]">
            Confirme a nova senha
            <TextInput
              aria-label="Confirme a nova senha"
              type="password"
              value={confirmation}
              onChange={(event) =>
                changeField('confirmation', event.target.value)
              }
              autoComplete="new-password"
              aria-invalid={Boolean(errors.confirmation)}
              aria-describedby={
                errors.confirmation ? 'confirmation-error' : undefined
              }
              required
            />
            {errors.confirmation && (
              <FieldError id="confirmation-error">
                {errors.confirmation}
              </FieldError>
            )}
          </label>
          {error && <FeedbackMessage variant="error">{error}</FeedbackMessage>}
          <Button fullWidth className="transition-colors" disabled={busy}>
            {busy ? 'Salvando…' : 'Salvar senha'}
          </Button>
        </form>
      </section>
    </main>
  )
}
