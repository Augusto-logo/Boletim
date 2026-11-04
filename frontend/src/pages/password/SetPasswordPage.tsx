import { useState, type SubmitEvent } from 'react'
import { useNavigate } from 'react-router-dom'

import { useAuth } from '@/auth/AuthContext'
import { setInitialPassword } from '@/auth/services'
import { Button } from '@components/Button'
import { FeedbackMessage } from '@components/FeedbackMessage'
import { TextInput } from '@components/TextInput'

export function SetPasswordPage() {
  const { refresh } = useAuth()
  const navigate = useNavigate()
  const [newPassword, setNewPassword] = useState('')
  const [confirmation, setConfirmation] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    if (newPassword.length < 9) {
      setError('A senha deve ter pelo menos 9 caracteres.')
      return
    }
    if (newPassword !== confirmation) {
      setError('As senhas não correspondem.')
      return
    }
    setBusy(true)
    try {
      await setInitialPassword(newPassword)
      await refresh()
      navigate('/dashboard')
    } catch (failure) {
      setError(
        failure instanceof Error
          ? failure.message
          : 'Não foi possível definir a senha.',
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
        <form className="mt-5 flex flex-col gap-4" onSubmit={submit}>
          <label className="flex flex-col gap-[7px] text-[11px] font-semibold text-[#465768]">
            Nova senha
            <TextInput
              aria-label="Nova senha"
              type="password"
              value={newPassword}
              onChange={(event) => setNewPassword(event.target.value)}
              minLength={9}
              autoComplete="new-password"
              required
            />
          </label>
          <label className="flex flex-col gap-[7px] text-[11px] font-semibold text-[#465768]">
            Confirme a nova senha
            <TextInput
              aria-label="Confirme a nova senha"
              type="password"
              value={confirmation}
              onChange={(event) => setConfirmation(event.target.value)}
              minLength={9}
              autoComplete="new-password"
              required
            />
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
