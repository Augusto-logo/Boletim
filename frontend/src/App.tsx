import { Navigate, Route, Routes } from 'react-router-dom'

import { useAuth } from '@/auth/AuthContext'
import { AppShell } from '@components/AppShell'
import { AdminDashboardPage } from '@pages/dashboard/AdminDashboardPage'
import { ProfessorDashboardPage } from '@pages/dashboard/ProfessorDashboardPage'
import { LoginPage } from '@pages/login/LoginPage'
import { SetPasswordPage } from '@pages/password/SetPasswordPage'
import { ProfessorsPage } from '@pages/professors/ProfessorsPage'
import { ProfilePage } from '@pages/profile/ProfilePage'
import { ReportCardsPage } from '@pages/report-cards/ReportCardsPage'
import { SendReportCardPage } from '@pages/send-report-card/SendReportCardPage'

function HomeRedirect() {
  const { user } = useAuth()
  if (!user) return <Navigate to="/login" replace />
  return <Navigate to="/dashboard" replace />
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
        path="/set-password"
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
        <Route path="/dashboard" element={<RoleDashboard />} />
        <Route
          path="/send-report-card"
          element={
            user?.must_change_password ? (
              <Navigate to="/set-password" replace />
            ) : (
              <SendReportCardPage />
            )
          }
        />
        <Route
          path="/profile"
          element={
            user?.role === 'administrator' && !user.must_change_password ? (
              <ProfilePage />
            ) : user?.must_change_password ? (
              <Navigate to="/set-password" replace />
            ) : (
              <Navigate to="/dashboard" replace />
            )
          }
        />
        <Route
          path="/professors"
          element={
            user?.role === 'administrator' && !user.must_change_password ? (
              <ProfessorsPage />
            ) : user?.must_change_password ? (
              <Navigate to="/set-password" replace />
            ) : (
              <Navigate to="/dashboard" replace />
            )
          }
        />
        <Route
          path="/report-cards"
          element={
            user?.role === 'administrator' && !user.must_change_password ? (
              <ReportCardsPage />
            ) : user?.must_change_password ? (
              <Navigate to="/set-password" replace />
            ) : (
              <Navigate to="/dashboard" replace />
            )
          }
        />
      </Route>
      <Route path="*" element={<HomeRedirect />} />
    </Routes>
  )
}

function RoleDashboard() {
  const { user } = useAuth()
  return user?.role === 'administrator' ? (
    <AdminDashboardPage />
  ) : (
    <ProfessorDashboardPage />
  )
}
