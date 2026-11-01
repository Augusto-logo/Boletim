import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowUpRight, BookOpen, ShieldCheck, UsersRound } from 'lucide-react'

import { useAuth } from '@/auth/AuthContext'
import { DashboardLoadError } from './components'
import { getDashboardSummary } from './services'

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
      <div className="mb-7 flex items-end justify-between gap-6 max-[620px]:mb-5 max-[620px]:flex-col max-[620px]:items-start max-[620px]:gap-3.25">
        <div>
          <span className="text-[10px] font-bold tracking-[1.05px] text-[#7b8996]">
            ÁREA ADMINISTRATIVA
          </span>
          <h1 className="my-2 mb-1.5 text-[29px] font-bold tracking-[-0.8px] text-boletim-navy max-[620px]:text-[25px]">
            Olá, {user?.display_name || user?.username}
          </h1>
          <p className="m-0 text-[13px] leading-[1.65] text-boletim-muted">
            Acompanhe e gerencie o acesso à plataforma.
          </p>
        </div>
        <span className="flex items-center gap-2 rounded-[30px] border border-boletim-border bg-white px-3 py-2 text-[11px] whitespace-nowrap text-[#536272]">
          <span className="size-[7px] rounded-full bg-[#39a778]" /> Conta
          Administrador
        </span>
      </div>
      {loadError && <DashboardLoadError />}
      <section className="mb-5 grid grid-cols-3 gap-4 max-[850px]:grid-cols-2 max-[620px]:grid-cols-2 max-[620px]:gap-[9px]">
        <article className="flex min-h-45 flex-col items-start rounded-[11px] border border-boletim-border bg-white p-5 shadow-[0_2px_6px_#23394a08] max-[620px]:min-h-[155px] max-[620px]:p-[14px]">
          <span className="mb-[17px] grid size-[37px] place-items-center rounded-[9px] bg-[#eaf1f7] text-[#315c7b] max-[620px]:mb-3">
            <UsersRound size={20} />
          </span>
          <span className="text-xs text-boletim-muted">
            Professores cadastrados
          </span>
          <strong className="mt-1.5 text-[27px] leading-[1.2] text-boletim-navy max-[620px]:text-[23px]">
            {professorCount ?? '—'}
          </strong>
          <Link
            className="mt-[11px] flex items-center gap-[3px] text-[11px] text-[#287a87]"
            to="/professors"
          >
            Ver equipe <ArrowUpRight size={15} />
          </Link>
        </article>
        <article className="flex min-h-45 flex-col items-start rounded-[11px] border border-boletim-border bg-white p-5 shadow-[0_2px_6px_#23394a08] max-[620px]:min-h-[155px] max-[620px]:p-[14px]">
          <span className="mb-[17px] grid size-[37px] place-items-center rounded-[9px] bg-[#e8f5ef] text-[#31825b] max-[620px]:mb-3">
            <ShieldCheck size={20} />
          </span>
          <span className="text-xs text-boletim-muted">Acesso do sistema</span>
          <strong className="mt-[10px] text-[17px] text-boletim-navy">
            Protegido
          </strong>
          <span className="mt-[9px] text-[11px] text-[#8a96a1]">
            Autenticação por sessão segura
          </span>
        </article>
        <article className="flex min-h-45 flex-col items-start rounded-[11px] border border-boletim-border bg-[#fbfcfd] p-5 shadow-[0_2px_6px_#23394a08] max-[850px]:col-span-2 max-[620px]:col-span-1 max-[620px]:min-h-[155px] max-[620px]:p-[14px]">
          <span className="mb-[17px] grid size-[37px] place-items-center rounded-[9px] bg-[#fbf1df] text-[#a87824] max-[620px]:mb-3">
            <BookOpen size={20} />
          </span>
          <span className="text-xs text-boletim-muted">Boletins escolares</span>
          <strong className="mt-[10px] text-[17px] text-boletim-navy">
            Em breve
          </strong>
          <span className="mt-[9px] text-[11px] text-[#8a96a1]">
            Este módulo ainda não está disponível.
          </span>
        </article>
      </section>
      <section className="flex min-h-[225px] items-center justify-between overflow-hidden rounded-[11px] border border-boletim-border bg-white px-8 py-7 shadow-[0_2px_6px_#23394a08] max-[620px]:p-[22px]">
        <div>
          <span className="text-[10px] font-bold tracking-[1.05px] text-[#7b8996]">
            PRÓXIMOS PASSOS
          </span>
          <h2 className="my-[9px] mb-[7px] text-[19px] tracking-[-0.3px] text-boletim-navy">
            Gerencie sua equipe
          </h2>
          <p className="mb-5 max-w-[490px] text-[13px] leading-[1.7] text-boletim-muted">
            Cadastre Professores, mantenha seus dados atualizados e redefina
            senhas temporárias quando necessário.
          </p>
          <Link
            className="inline-flex items-center justify-center gap-2 rounded-[7px] border border-transparent bg-boletim-navy px-[15px] py-[10px] text-xs font-semibold text-white hover:bg-boletim-navy-dark"
            to="/professors"
          >
            Gerenciar Professores <ArrowUpRight size={16} />
          </Link>
        </div>
        <div className="mr-[5%] grid size-40 place-items-center rounded-full bg-[#edf3f6] text-[#456980] max-[850px]:mr-0 max-[850px]:size-[125px] max-[620px]:hidden">
          <UsersRound size={82} strokeWidth={1.1} />
        </div>
      </section>
    </div>
  )
}
