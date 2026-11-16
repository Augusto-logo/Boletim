import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowUpRight, BookOpen, Send, UsersRound } from 'lucide-react'

import { useAuth } from '@/auth/AuthContext'
import {
  DashboardLoadError,
  InitialPasswordNotice,
  InstitutionalWhatsAppNotice,
} from './components'
import { getDashboardSummary } from './services'

const cardClass =
  'flex min-h-[220px] flex-col items-start rounded-[11px] border border-boletim-border bg-white p-5 shadow-[0_2px_6px_#23394a08] max-[620px]:min-h-[190px] max-[620px]:p-[14px]'

const iconClass =
  'mb-[17px] grid size-[37px] place-items-center rounded-[9px] max-[620px]:mb-3'

const cardLinkClass =
  'mt-auto inline-flex items-center gap-1 pt-5 text-[11px] font-semibold text-[#287a87]'

export function AdminDashboardPage() {
  const { user } = useAuth()
  const [professorCount, setProfessorCount] = useState<number | null>(null)
  const [loadError, setLoadError] = useState(false)
  useEffect(() => {
    getDashboardSummary()
      .then(({ professor_count }) => {
        setProfessorCount(professor_count)
        setLoadError(false)
      })
      .catch(() => {
        setProfessorCount(null)
        setLoadError(true)
      })
  }, [])

  return (
    <div className="mx-auto max-w-295">
      <InitialPasswordNotice />
      <InstitutionalWhatsAppNotice />
      <div className="mb-7 flex items-end justify-between gap-6 max-[620px]:mb-5 max-[620px]:flex-col max-[620px]:items-start max-[620px]:gap-3.25">
        <div>
          <span className="text-[10px] font-bold tracking-[1.05px] text-[#7b8996]">
            ÁREA ADMINISTRATIVA
          </span>
          <h1 className="text-boletim-navy my-2 mb-1.5 text-[29px] font-bold tracking-[-0.8px] max-[620px]:text-[25px]">
            Olá, {user?.display_name || user?.username}
          </h1>
          <p className="text-boletim-muted m-0 text-[13px] leading-[1.65]">
            Gerenciamento de professores e boletins.
          </p>
        </div>
      </div>
      {loadError && <DashboardLoadError />}
      <section
        aria-label="Gerenciamento administrativo"
        className="grid grid-cols-3 gap-4 max-[850px]:grid-cols-2 max-[620px]:grid-cols-1 max-[620px]:gap-[9px]"
      >
        <article className={cardClass}>
          <span className={`${iconClass} bg-[#eaf1f7] text-[#315c7b]`}>
            <BookOpen size={20} />
          </span>
          <h2 className="text-boletim-navy m-0 text-[15px] font-semibold">
            Gerenciar boletins
          </h2>
          <p className="text-boletim-muted mt-2 mb-0 text-xs/5">
            Envie lotes em PDF e consulte boletins individuais.
          </p>
          <Link className={cardLinkClass} to="/boletins">
            Acessar boletins <ArrowUpRight size={15} />
          </Link>
        </article>
        <article className={cardClass}>
          <span className={`${iconClass} bg-[#e8f5ef] text-[#31825b]`}>
            <UsersRound size={20} />
          </span>
          <h2 className="text-boletim-navy m-0 text-[15px] font-semibold">
            Gerenciar professores
          </h2>
          <strong className="text-boletim-navy mt-3 text-[27px] leading-[1.2] max-[620px]:text-[23px]">
            {professorCount ?? '—'}
          </strong>
          <span className="text-boletim-muted mt-1 text-xs">
            professores cadastrados
          </span>
          <Link className={cardLinkClass} to="/professores">
            Ver professores <ArrowUpRight size={15} />
          </Link>
        </article>
        <article className={cardClass}>
          <span className={`${iconClass} bg-[#fbf1df] text-[#a87824]`}>
            <Send size={19} />
          </span>
          <h2 className="text-boletim-navy m-0 text-[15px] font-semibold">
            Formulário de envio de boletins
          </h2>
          <p className="text-boletim-muted mt-2 mb-0 text-xs/5">
            Envie boletins individuais aos responsáveis.
          </p>
          <Link className={cardLinkClass} to="/enviar-boletins">
            Abrir formulário <ArrowUpRight size={15} />
          </Link>
        </article>
      </section>
    </div>
  )
}
