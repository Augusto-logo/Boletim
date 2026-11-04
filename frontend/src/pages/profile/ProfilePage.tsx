import { useEffect, useState, type SubmitEvent } from 'react'
import { Save } from 'lucide-react'

import { Button } from '@components/Button'
import { FeedbackMessage } from '@components/FeedbackMessage'
import { TextInput } from '@components/TextInput'
import { getProfile, updateProfile } from '@pages/profile/services'
import type { Profile } from '@pages/profile/types'

export function ProfilePage() {
  const [profile, setProfile] = useState<Profile>({
    display_name: '',
    whatsapp_number: '',
  })
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  useEffect(() => {
    getProfile()
      .then(setProfile)
      .catch((failure: Error) => {
        setError(failure.message)
      })
  }, [])

  async function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    setBusy(true)
    setError('')
    setMessage('')
    try {
      setProfile(await updateProfile(profile))
      setMessage('Perfil atualizado com sucesso.')
    } catch (failure) {
      setError(
        failure instanceof Error
          ? failure.message
          : 'Não foi possível salvar o perfil.',
      )
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="mx-auto max-w-190">
      <div className="mb-7 flex items-end justify-between gap-6 max-[620px]:mb-5 max-[620px]:flex-col max-[620px]:items-start">
        <div>
          <span className="text-[10px] font-bold tracking-[1.05px] text-[#7b8996]">
            CONFIGURAÇÕES
          </span>
          <h1 className="text-boletim-navy my-2 mb-1.5 text-[29px] font-bold tracking-[-0.8px] max-[620px]:text-[25px]">
            Perfil institucional
          </h1>
          <p className="text-boletim-muted m-0 text-[13px] leading-[1.65]">
            Informações da conta Administrador e do número remetente.
          </p>
        </div>
      </div>
      <section className="border-boletim-border rounded-[11px] border bg-white p-[25px] shadow-[0_2px_6px_#23394a08] max-[620px]:p-[18px]">
        <form className="flex flex-col gap-4" onSubmit={submit}>
          <label className="flex flex-col gap-[7px] text-[11px] font-semibold text-[#465768]">
            Nome de exibição
            <TextInput
              value={profile.display_name}
              onChange={(event) =>
                setProfile({ ...profile, display_name: event.target.value })
              }
              required
              maxLength={200}
            />
          </label>
          <label className="flex flex-col gap-[7px] text-[11px] font-semibold text-[#465768]">
            Número remetente institucional (E.164)
            <TextInput
              value={profile.whatsapp_number}
              onChange={(event) =>
                setProfile({ ...profile, whatsapp_number: event.target.value })
              }
              placeholder="+5531999990000"
              maxLength={16}
            />
            <small className="text-[10px] font-normal text-[#81909b]">
              Opcional enquanto a integração WhatsApp não estiver configurada.
            </small>
          </label>
          {message && (
            <FeedbackMessage variant="success">{message}</FeedbackMessage>
          )}
          {error && <FeedbackMessage variant="error">{error}</FeedbackMessage>}
          <div className="flex justify-end gap-[9px] pt-1.5">
            <Button
              className="disabled:cursor-wait disabled:opacity-60"
              disabled={busy}
            >
              <Save size={16} />
              {busy ? 'Salvando…' : 'Salvar alterações'}
            </Button>
          </div>
        </form>
      </section>
    </div>
  )
}
