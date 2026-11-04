import { useState, type SubmitEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { ArrowRight, BookOpen, Eye, EyeOff } from 'lucide-react'

import { useAuth } from '@/auth/AuthContext'
import { Button } from '@components/Button'
import { FeedbackMessage } from '@components/FeedbackMessage'
import { TextInput } from '@components/TextInput'
import { errorMessage } from '@utils/errors'

export function LoginPage() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [rememberMe, setRememberMe] = useState(false)
  const [showPassword, setShowPassword] = useState(false)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    setBusy(true)
    try {
      const user = await login(username, password, rememberMe)
      navigate(user.must_change_password ? '/set-password' : '/dashboard')
    } catch (failure) {
      setError(
        errorMessage(failure, 'Não foi possível entrar. Verifique seus dados.'),
      )
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className="grid min-h-screen grid-cols-[60%_40%] bg-[#f5f7f4] max-[720px]:grid-cols-1">
      <section className="relative flex min-h-screen flex-col justify-center overflow-hidden bg-[#8fc74a] px-[clamp(32px,7vw,100px)] py-12 text-[#373435] after:absolute after:right-[-210px] after:bottom-[-145px] after:h-[410px] after:rounded-full after:border after:border-[#373435]/10 after:shadow-[0_0_0_50px_#37343507,0_0_0_100px_#37343504] max-[720px]:min-h-0 max-[720px]:px-7 max-[720px]:py-8">
        <div className="z-10 flex items-center gap-3 text-2xl font-bold tracking-[-0.5px]">
          <span className="inline-grid size-12 place-items-center rounded-xl bg-white/45 text-[#373435]">
            <BookOpen size={28} />
          </span>{' '}
          Boletim
        </div>
        <div className="z-10 mt-10 max-w-[620px] max-[720px]:mt-5">
          <h1 className="m-0 text-[clamp(30px,3.5vw,48px)] leading-[1.12] font-bold tracking-[-1.2px] text-[#373435]">
            Plataforma de Gerenciamento de Boletins
          </h1>
          <p className="mt-4 text-base/relaxed text-[#373435]">
            Envio de Boletins via WhatsApp
          </p>
        </div>
      </section>
      <section className="grid min-h-screen place-items-center px-8 py-12 max-[720px]:min-h-0 max-[720px]:px-6 max-[720px]:py-9">
        <div className="w-[min(410px,100%)] rounded-2xl border border-[#e1e7de] bg-white p-9 shadow-[0_16px_45px_#253b2412] max-[720px]:p-7">
          <h2 className="m-0 text-[26px] font-bold tracking-[-0.5px] text-[#373435]">
            Insira suas credenciais
          </h2>
          <form className="mt-7 flex flex-col gap-5" onSubmit={submit}>
            <label className="flex flex-col gap-2 text-sm font-semibold text-[#373435]">
              Usuário
              <TextInput
                autoComplete="username"
                value={username}
                onChange={(event) => setUsername(event.target.value)}
                required
                autoFocus
              />
            </label>
            <label className="flex flex-col gap-2 text-sm font-semibold text-[#373435]">
              Senha
              <span className="flex h-11 items-center gap-2 rounded-md border border-[#dce3e8] pr-2 pl-[11px] focus-within:border-[#618d2c] focus-within:ring-[3px] focus-within:ring-[#8fc74a30] [&>input]:flex-1">
                <TextInput
                  variant="compact"
                  type={showPassword ? 'text' : 'password'}
                  autoComplete="current-password"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  required
                />
                <button
                  type="button"
                  className="grid size-8 place-items-center rounded-sm text-[#596354] hover:bg-[#f0f4ec] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#618d2c]"
                  aria-label={showPassword ? 'Ocultar senha' : 'Mostrar senha'}
                  aria-pressed={showPassword}
                  onClick={() => setShowPassword(!showPassword)}
                >
                  {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                </button>
              </span>
            </label>
            <label className="flex cursor-pointer items-center gap-2 text-sm text-[#373435]">
              <input
                type="checkbox"
                checked={rememberMe}
                onChange={(event) => setRememberMe(event.target.checked)}
                className="size-4 accent-[#618d2c]"
              />
              Manter sessão por 1 dia
            </label>
            {error && (
              <FeedbackMessage variant="error">{error}</FeedbackMessage>
            )}
            <Button
              fullWidth
              className="min-h-12 text-sm transition-colors"
              type="submit"
              disabled={busy}
            >
              {busy ? (
                'Entrando…'
              ) : (
                <>
                  Entrar <ArrowRight size={17} />
                </>
              )}
            </Button>
          </form>
          <p className="mt-6 text-center text-xs/relaxed text-[#596354]">
            Problemas para acessar? Procure o Administrador do sistema.
          </p>
        </div>
      </section>
    </main>
  )
}
