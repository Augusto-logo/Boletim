import { BookOpen, CircleHelp } from 'lucide-react'

import { useAuth } from '@/auth/AuthContext'

export function ProfessorDashboardPage() {
  const { user } = useAuth()
  return (
    <div className="mx-auto max-w-295">
      <div className="mb-7 flex items-end justify-between gap-6 max-[620px]:mb-5 max-[620px]:flex-col max-[620px]:items-start">
        <div>
          <span className="text-[10px] font-bold tracking-[1.05px] text-[#7b8996]">
            ÁREA DO PROFESSOR
          </span>
          <h1 className="my-2 mb-1.5 text-[29px] font-bold tracking-[-0.8px] text-boletim-navy max-[620px]:text-[25px]">
            Olá, {user?.display_name || user?.username}
          </h1>
          <p className="m-0 text-[13px] leading-[1.65] text-boletim-muted">
            Bem-vindo à plataforma Boletim.
          </p>
        </div>
      </div>
      <section className="flex flex-col items-center rounded-[11px] border border-boletim-border bg-white px-6 py-16 text-center shadow-[0_2px_6px_#23394a08]">
        <span className="grid size-[54px] place-items-center rounded-full bg-[#edf3f6] text-[#426b84]">
          <BookOpen size={28} />
        </span>
        <h2 className="my-4 mb-2 text-[19px] text-boletim-navy">
          Seu espaço de trabalho
        </h2>
        <p className="m-0 max-w-[430px] text-[13px] leading-[1.65] text-[#778593]">
          As informações de cursos e boletins aparecerão aqui quando esses
          módulos estiverem disponíveis.
        </p>
        <span className="mt-6 flex items-center gap-[7px] rounded-md bg-[#f5f8fa] px-3 py-[9px] text-[11px] text-[#728391]">
          <CircleHelp size={16} /> Nenhuma ação é necessária no momento.
        </span>
      </section>
    </div>
  )
}
