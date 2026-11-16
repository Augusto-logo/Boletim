import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'

import { useAuth } from '@/auth/AuthContext'
import { getWhatsAppStatus } from '@api/whatsapp'
import { FeedbackMessage } from '@components/FeedbackMessage'

export function DashboardLoadError() {
  return (
    <FeedbackMessage variant="error" className="mb-5">
      Não foi possível carregar o total de Professores.
    </FeedbackMessage>
  )
}

export function InitialPasswordNotice() {
  const { user } = useAuth()
  if (!user?.must_change_password) return null

  return (
    <div
      className="mb-6 flex flex-wrap items-center justify-between gap-3 rounded-[9px] border border-[#ead9ad] bg-[#fff9eb] px-4 py-3 text-[12px]/5 text-[#765918]"
      role="status"
    >
      <span>
        Sua senha inicial ainda não foi alterada. Troque-a para liberar as
        operações.
      </span>
      <Link
        className="font-semibold text-[#765918] underline underline-offset-2"
        to="/definir-senha"
      >
        Trocar senha inicial
      </Link>
    </div>
  )
}

export function InstitutionalWhatsAppNotice() {
  const { user } = useAuth()
  const [missing, setMissing] = useState(false)

  useEffect(() => {
    if (user?.role !== 'administrator' || user.must_change_password) return
    let active = true
    getWhatsAppStatus()
      .then((data) => {
        if (active) setMissing(data.status === 'not_configured')
      })
      .catch(() => {
        if (active) setMissing(false)
      })
    return () => {
      active = false
    }
  }, [user?.role, user?.must_change_password])

  if (!missing) return null

  return (
    <div
      className="mb-6 flex flex-wrap items-center justify-between gap-3 rounded-[9px] border border-[#ead9ad] bg-[#fff9eb] px-4 py-3 text-[12px]/5 text-[#765918]"
      role="status"
    >
      <span>
        Nenhum telefone institucional está registrado. Cadastre o número para
        enviar boletins pelo WhatsApp.
      </span>
      <Link
        className="font-semibold text-[#765918] underline underline-offset-2"
        to="/perfil"
      >
        Cadastrar número
      </Link>
    </div>
  )
}
