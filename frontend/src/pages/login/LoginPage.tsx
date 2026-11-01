import { useState, type SubmitEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { ArrowRight, BookOpen, LockKeyhole } from 'lucide-react'

import { useAuth } from '@/auth/AuthContext'
import { Button } from '@components/Button'
import { FeedbackMessage } from '@components/FeedbackMessage'
import { TextInput } from '@components/TextInput'

export function LoginPage() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    setBusy(true)
    try {
      const user = await login(username, password)
      navigate(user.must_change_password ? '/password' : '/dashboard')
    } catch (failure) {
      setError(
        failure instanceof Error
          ? failure.message
          : 'Não foi possível entrar. Verifique seus dados.',
      )
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className="grid min-h-screen grid-cols-[minmax(300px,44%)_1fr] bg-white max-[620px]:grid-cols-1">
      <section className="relative flex min-h-screen w-[410px] flex-col justify-between overflow-hidden bg-boletim-navy px-[clamp(30px,6vw,88px)] py-[35px] text-white after:absolute after:right-[-210px] after:bottom-[-145px] after:h-[410px] after:rounded-full after:border after:border-white/10 after:shadow-[0_0_0_50px_#ffffff07,0_0_0_100px_#ffffff04] max-[620px]:min-h-[210px] max-[620px]:px-[25px] max-[620px]:py-[23px]">
        <div className="z-10 flex items-center gap-[10px] text-[17px] font-bold">
          <span className="inline-grid size-[34px] place-items-center rounded-[9px] bg-white/10 text-white">
            <BookOpen size={21} />
          </span>{' '}
          Boletim
        </div>
        <div className="z-10 mt-[-30px] max-[620px]:my-[26px]">
          <span className="text-[10px] font-bold tracking-[1.05px] text-[#c3d5e2]">
            PLATAFORMA ESCOLAR
          </span>
          <h1 className="my-[15px] text-[clamp(29px,3vw,42px)] leading-[1.2] tracking-[-1px] text-white max-[620px]:text-[28px]">
            Boletins escolares,
            <br />
            com cuidado e clareza.
          </h1>
          <p className="max-w-[370px] text-[13px] leading-[1.7] text-[#d0dbe3] max-[620px]:hidden">
            Um espaço seguro para apoiar a comunicação entre escola e famílias.
          </p>
        </div>
        <span className="z-10 text-[10px] text-[#b6c7d3] max-[620px]:hidden">
          © 2026 Boletim
        </span>
      </section>
      <section className="grid place-items-center p-9 max-[620px]:px-6 max-[620px]:py-10">
        <div className="w-[min(370px,100%)]">
          <span className="text-[10px] font-bold tracking-[1.05px] text-[#7b8996]">
            ACESSO À PLATAFORMA
          </span>
          <h2 className="my-[11px] mb-[5px] text-[28px] tracking-[-0.7px] text-boletim-navy">
            Bem-vindo
          </h2>
          <p className="m-0 text-[13px] leading-[1.65] text-boletim-muted">
            Entre com suas credenciais institucionais.
          </p>
          <form className="mt-[30px] flex flex-col gap-4" onSubmit={submit}>
            <label className="flex flex-col gap-[7px] text-xs font-semibold text-[#465768]">
              Usuário
              <TextInput
                autoComplete="username"
                value={username}
                onChange={(event) => setUsername(event.target.value)}
                required
                autoFocus
              />
            </label>
            <label className="flex flex-col gap-[7px] text-xs font-semibold text-[#465768]">
              Senha
              <span className="flex h-10 items-center gap-2 rounded-md border border-[#dce3e8] pl-[11px] text-[#94a0a9] focus-within:border-[#6c92aa] focus-within:ring-[3px] focus-within:ring-[#254b6310] [&>input]:flex-1">
                <LockKeyhole size={16} />
                <TextInput
                  variant="compact"
                  type="password"
                  autoComplete="current-password"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  required
                />
              </span>
            </label>
            {error && (
              <FeedbackMessage variant="error">{error}</FeedbackMessage>
            )}
            <Button
              fullWidth
              className="transition-colors"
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
          <p className="mt-6 text-center text-[10px] text-[#87939c]">
            Problemas para acessar? Procure o Administrador do sistema.
          </p>
        </div>
      </section>
    </main>
  )
}
