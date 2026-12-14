import { Navigate, Route, Routes } from 'react-router-dom'

import { useAuth } from '@/auth/AuthContext'
import { AppShell } from '@components/AppShell'
import { AuditPage } from '@pages/audit/AuditPage'
import { SuperUserDashboardPage } from '@pages/dashboard/SuperUserDashboardPage'
import { UserDashboardPage } from '@pages/dashboard/UserDashboardPage'
import { LoginPage } from '@pages/login/LoginPage'
import { SetPasswordPage } from '@pages/password/SetPasswordPage'
import { ProfilePage } from '@pages/profile/ProfilePage'
import { ReportCardsPage } from '@pages/report-cards/ReportCardsPage'
import { SendReportCardPage } from '@pages/send-report-card/SendReportCardPage'
import { UsersPage } from '@pages/users/UsersPage'

function HomeRedirect() {
  const { user } = useAuth()
  if (!user) return <Navigate to="/login" replace />
  return <Navigate to="/painel" replace />
}

export default function App() {
  const { user, loading } = useAuth()
  if (loading)
    return (
      <div className="grid min-h-screen place-items-center text-slate-500">
        Carregando…
      </div>
    )

  return (
    <Routes>
      <Route path="/login" element={user ? <HomeRedirect /> : <LoginPage />} />
      <Route path="/" element={<HomeRedirect />} />
      <Route
        path="/definir-senha"
        element={
          user?.must_change_password ? (
            <SetPasswordPage />
          ) : user ? (
            <HomeRedirect />
          ) : (
            <Navigate to="/login" replace />
          )
        }
      />
      <Route element={user ? <AppShell /> : <Navigate to="/login" replace />}>
        <Route path="/painel" element={<AccountDashboard />} />
        <Route
          path="/enviar-boletins"
          element={
            user?.must_change_password ? (
              <Navigate to="/definir-senha" replace />
            ) : (
              <SendReportCardPage />
            )
          }
        />
        <Route
          path="/perfil"
          element={
            user && !user.must_change_password ? (
              <ProfilePage />
            ) : user?.must_change_password ? (
              <Navigate to="/definir-senha" replace />
            ) : (
              <Navigate to="/painel" replace />
            )
          }
        />
        <Route
          path="/usuarios"
          element={
            user?.is_super_user && !user.must_change_password ? (
              <UsersPage />
            ) : user?.must_change_password ? (
              <Navigate to="/definir-senha" replace />
            ) : (
              <Navigate to="/painel" replace />
            )
          }
        />
        <Route
          path="/boletins"
          element={
            user?.is_super_user && !user.must_change_password ? (
              <ReportCardsPage />
            ) : user?.must_change_password ? (
              <Navigate to="/definir-senha" replace />
            ) : (
              <Navigate to="/painel" replace />
            )
          }
        />
        <Route
          path="/auditoria"
          element={
            user?.is_super_user && !user.must_change_password ? (
              <AuditPage />
            ) : user?.must_change_password ? (
              <Navigate to="/definir-senha" replace />
            ) : (
              <Navigate to="/painel" replace />
            )
          }
        />
      </Route>
      <Route path="*" element={<HomeRedirect />} />
    </Routes>
  )
}

function AccountDashboard() {
  const { user } = useAuth()
  return user?.is_super_user ? (
    <SuperUserDashboardPage />
  ) : (
    <UserDashboardPage />
  )
}
