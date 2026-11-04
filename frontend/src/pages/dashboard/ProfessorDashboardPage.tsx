import { Link } from 'react-router-dom'
import { Send } from 'lucide-react'

import { useAuth } from '@/auth/AuthContext'
import { InitialPasswordNotice } from './components'

export function ProfessorDashboardPage() {
  const { user } = useAuth()
  return (
    <div className="mx-auto max-w-295">
      <InitialPasswordNotice />
      <div className="mb-7 flex items-end justify-between gap-6 max-[620px]:mb-5 max-[620px]:flex-col max-[620px]:items-start">
        <div>
          <span className="text-[10px] font-bold tracking-[1.05px] text-[#7b8996]">
            ÁREA DO PROFESSOR
          </span>
          <h1 className="my-2 mb-1.5 text-[29px] font-bold tracking-[-0.8px] text-boletim-navy max-[620px]:text-[25px]">
            Olá, {user?.display_name || user?.username}
          </h1>
        </div>
      </div>
      <Link
        to="/send-report-card"
        aria-label="Formulário de envio de boletins"
        className="flex min-h-[220px] max-w-[400px] flex-col items-start rounded-[11px] border border-boletim-border bg-white p-5 text-inherit no-underline shadow-[0_2px_6px_#23394a08] max-[620px]:min-h-[190px] max-[620px]:p-[14px]"
      >
        <span className="mb-[17px] grid size-[37px] place-items-center rounded-[9px] bg-[#fbf1df] text-[#a87824] max-[620px]:mb-3">
          <Send size={19} />
        </span>
        <h2 className="m-0 text-[15px] font-semibold text-boletim-navy">
          Formulário de envio de boletins
        </h2>
        <p className="mt-2 mb-0 text-xs/5 text-boletim-muted">
          Envie boletins individuais aos responsáveis.
        </p>
      </Link>
    </div>
  )
}
