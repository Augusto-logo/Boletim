import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import {
  BookOpen,
  Files,
  LayoutDashboard,
  LogOut,
  ScrollText,
  UserRound,
  UsersRound,
} from 'lucide-react'

import { useAuth } from '@/auth/AuthContext'
import { AcademicPeriodIndicator } from './AcademicPeriodIndicator'

function sideLinkClass(isActive: boolean) {
  return `flex items-center gap-[11px] rounded-[7px] px-[13px] py-[11px] text-[13px] font-medium text-[#5e6b79] hover:bg-[#edf3f6] hover:text-[#18354c] max-[620px]:h-10 max-[620px]:w-10 max-[620px]:justify-center max-[620px]:p-0 max-[620px]:text-[0px] ${isActive ? 'bg-[#edf3f6] text-[#18354c]' : ''}`
}

export function AppShell() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const signOut = async () => {
    try {
      await logout()
    } finally {
      navigate('/login')
    }
  }

  return (
    <div className="min-h-screen">
      <header className="border-boletim-border sticky top-0 z-5 flex h-17 items-center justify-between border-b bg-white px-[34px] max-[620px]:h-15 max-[620px]:px-[17px] max-[380px]:px-[10px]">
        <NavLink
          className="text-boletim-navy flex items-center gap-[10px] text-lg font-bold tracking-[-0.4px]"
          to="/painel"
          aria-label="Boletim início"
        >
          <span className="bg-boletim-navy inline-grid size-[34px] place-items-center rounded-[9px] text-white">
            <BookOpen size={19} />
          </span>
          <span>Boletim</span>
        </NavLink>
        <div className="flex min-w-0 items-center gap-3 max-[620px]:gap-2">
          <AcademicPeriodIndicator />
          <span className="max-w-[22vw] truncate text-[13px] font-semibold text-[#475768] max-[620px]:max-w-[24vw] max-[620px]:text-[11px]">
            {user?.display_name || user?.username}
          </span>
          <button
            className="hover:text-boletim-navy cursor-pointer rounded-lg border-0 bg-transparent p-2 text-[#6e7b88] hover:bg-[#f0f4f6]"
            onClick={signOut}
            aria-label="Sair"
            title="Sair"
          >
            <LogOut size={18} />
          </button>
        </div>
      </header>
      <div className="flex min-h-[calc(100vh-68px)] max-[620px]:min-h-[calc(100vh-60px)]">
        <aside className="border-boletim-border flex w-60 flex-none flex-col gap-[7px] border-r bg-white px-[17px] py-[30px] max-[850px]:w-[195px] max-[620px]:w-[58px] max-[620px]:items-center max-[620px]:px-2 max-[620px]:py-[22px]">
          <span className="px-[13px] pb-[10px] text-[10px] font-bold tracking-[1.05px] text-[#7b8996] max-[620px]:p-0 max-[620px]:text-[0px]">
            MENU
          </span>
          <NavLink
            to="/painel"
            className={({ isActive }) => sideLinkClass(isActive)}
          >
            <LayoutDashboard size={17} /> Visão geral
          </NavLink>
          {user?.is_super_user && !user.must_change_password && (
            <NavLink
              to="/usuarios"
              className={({ isActive }) => sideLinkClass(isActive)}
            >
              <UsersRound size={17} /> Usuários
            </NavLink>
          )}
          {user?.is_super_user && !user.must_change_password && (
            <NavLink
              to="/boletins"
              className={({ isActive }) => sideLinkClass(isActive)}
            >
              <Files size={17} /> Boletins
            </NavLink>
          )}
          {user?.is_super_user && !user.must_change_password && (
            <NavLink
              to="/auditoria"
              className={({ isActive }) => sideLinkClass(isActive)}
            >
              <ScrollText size={17} /> Auditoria
            </NavLink>
          )}
          {user && !user.must_change_password && (
            <NavLink
              to="/perfil"
              className={({ isActive }) => sideLinkClass(isActive)}
            >
              <UserRound size={17} /> Meu perfil
            </NavLink>
          )}
        </aside>
        <main className="min-w-0 flex-1 px-[clamp(22px,4vw,62px)] py-[38px] max-[850px]:px-[22px] max-[850px]:py-[30px] max-[620px]:px-[14px] max-[620px]:py-[25px]">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
