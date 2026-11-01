import { useState, type SubmitEvent } from 'react'
import { useNavigate } from 'react-router-dom'

import { useAuth } from '@/auth/AuthContext'
import { changePassword } from '@/auth/services'
import { Button } from '@components/Button'
import { FeedbackMessage } from '@components/FeedbackMessage'
import { TextInput } from '@components/TextInput'

export function PasswordChangePage() {
  const { user, refresh, logout } = useAuth()
  const navigate = useNavigate()
  const required = Boolean(user?.must_change_password)
  const [newPassword, setNewPassword] = useState('')
  const [confirmation, setConfirmation] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    if (newPassword !== confirmation) {
      setError('As senhas não correspondem.')
      return
    }
    setBusy(true)
    try {
      await changePassword(newPassword)
      await refresh()
      navigate('/dashboard')
    } catch (failure) {
      setError(
        failure instanceof Error
          ? failure.message
          : 'Não foi possível alterar a senha.',
      )
    } finally {
      setBusy(false)
    }
  }

  async function signOut() {
    await logout()
    navigate('/login')
  }

  return (
    <main className="grid min-h-screen place-items-center bg-boletim-background p-6">
      <section className="w-[min(450px,100%)] rounded-xl border border-boletim-border bg-white p-[34px] shadow-[0_8px_30px_#23394a0a] max-[620px]:p-[25px]">
        <span className="text-[10px] font-bold tracking-[1.05px] text-[#7b8996]">
          SEGURANÇA DA CONTA
        </span>
        <h1 className="my-[10px] mb-[5px] text-2xl tracking-[-0.6px] text-boletim-navy">
          {required ? 'Defina sua nova senha' : 'Alterar senha'}
        </h1>
        <p className="mb-[23px] text-[13px] leading-[1.65] text-boletim-muted">
          {required
            ? 'Esta etapa é necessária antes de continuar.'
            : 'Escolha uma senha que você ainda não tenha usado.'}
        </p>
        <form className="mt-5 flex flex-col gap-4" onSubmit={submit}>
          <label className="flex flex-col gap-[7px] text-[11px] font-semibold text-[#465768]">
            Nova senha
            <TextInput
              type="password"
              value={newPassword}
              onChange={(event) => setNewPassword(event.target.value)}
              minLength={8}
              autoComplete="new-password"
              required
            />
          </label>
          <label className="flex flex-col gap-[7px] text-[11px] font-semibold text-[#465768]">
            Confirme a nova senha
            <TextInput
              type="password"
              value={confirmation}
              onChange={(event) => setConfirmation(event.target.value)}
              minLength={8}
              autoComplete="new-password"
              required
            />
          </label>
          {error && <FeedbackMessage variant="error">{error}</FeedbackMessage>}
          <Button fullWidth className="transition-colors" disabled={busy}>
            {busy ? 'Salvando…' : 'Salvar nova senha'}
          </Button>
        </form>
        {!required && (
          <button
            className="mt-[18px] cursor-pointer border-0 bg-transparent p-0 text-[11px] text-[#5c7181]"
            onClick={signOut}
          >
            Sair da conta
          </button>
        )}
      </section>
    </main>
  )
}
