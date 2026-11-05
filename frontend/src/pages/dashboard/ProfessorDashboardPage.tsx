import { Link } from 'react-router-dom'
import { ArrowUpRight, Send } from 'lucide-react'

import { useAuth } from '@/auth/AuthContext'
import { InitialPasswordNotice } from './components'

const cardLinkClass =
  'mt-auto inline-flex items-center gap-1 pt-5 text-[11px] font-semibold text-[#287a87]'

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
          <h1 className="text-boletim-navy my-2 mb-1.5 text-[29px] font-bold tracking-[-0.8px] max-[620px]:text-[25px]">
            Olá, {user?.display_name || user?.username}
          </h1>
        </div>
      </div>
      <section className="grid grid-cols-2 gap-4 max-[620px]:grid-cols-1">
        <article
          className="border-boletim-border flex min-h-[220px] max-w-[400px] flex-col items-start rounded-[11px] border bg-white p-5 shadow-[0_2px_6px_#23394a08] max-[620px]:min-h-[190px] max-[620px]:p-[14px]"
        >
          <span className="mb-[17px] grid size-[37px] place-items-center rounded-[9px] bg-[#fbf1df] text-[#a87824] max-[620px]:mb-3">
            <Send size={19} />
          </span>
          <h2 className="text-boletim-navy m-0 text-[15px] font-semibold">
            Formulário de envio de boletins
          </h2>
          <p className="text-boletim-muted mt-2 mb-0 text-xs/5">
            Envie boletins individuais aos responsáveis.
          </p>
          <Link className={cardLinkClass} to="/send-report-card">
            Abrir formulário <ArrowUpRight size={15} />
          </Link>
        </article>
      </section>
    </div>
  )
}
