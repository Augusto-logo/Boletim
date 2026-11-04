import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import {
  BookOpen,
  Files,
  LayoutDashboard,
  LogOut,
  UserRound,
  UsersRound,
} from 'lucide-react'

import { useAuth } from '@/auth/AuthContext'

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
      <header className="border-boletim-border sticky top-0 z-5 flex h-17 items-center justify-between border-b bg-white px-[34px] max-[620px]:h-15 max-[620px]:px-[17px]">
        <NavLink
          className="text-boletim-navy flex items-center gap-[10px] text-lg font-bold tracking-[-0.4px]"
          to="/dashboard"
          aria-label="Boletim início"
        >
          <span className="bg-boletim-navy inline-grid size-[34px] place-items-center rounded-[9px] text-white">
            <BookOpen size={19} />
          </span>
          <span>Boletim</span>
        </NavLink>
        <div className="flex items-center gap-3 max-[620px]:gap-2">
          <span className="text-[13px] font-semibold text-[#475768] max-[620px]:text-[11px]">
            {user?.display_name || user?.username}
          </span>
          {user?.role === 'administrator' && (
            <span
              aria-label="Conta de Administrador"
              className="border-boletim-border flex items-center gap-2 rounded-[30px] border bg-white px-3 py-2 text-[11px] whitespace-nowrap text-[#536272] max-[620px]:gap-1.5 max-[620px]:px-2 max-[620px]:py-1.5 max-[620px]:text-[9px]"
            >
              <span className="size-[7px] rounded-full bg-[#39a778]" />
              Conta Administrador
            </span>
          )}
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
            to="/dashboard"
            className={({ isActive }) => sideLinkClass(isActive)}
          >
            <LayoutDashboard size={17} /> Visão geral
          </NavLink>
          {user?.role === 'administrator' && !user.must_change_password && (
            <NavLink
              to="/professors"
              className={({ isActive }) => sideLinkClass(isActive)}
            >
              <UsersRound size={17} /> Professores
            </NavLink>
          )}
          {user?.role === 'administrator' && !user.must_change_password && (
            <NavLink
              to="/report-cards"
              className={({ isActive }) => sideLinkClass(isActive)}
            >
              <Files size={17} /> Boletins
            </NavLink>
          )}
          {user?.role === 'administrator' && !user.must_change_password && (
            <NavLink
              to="/profile"
              className={({ isActive }) => sideLinkClass(isActive)}
            >
              <UserRound size={17} /> Perfil institucional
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
