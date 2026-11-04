import { Navigate, Route, Routes } from 'react-router-dom'

import { useAuth } from '@/auth/AuthContext'
import { AppShell } from '@components/AppShell'
import { AdminDashboardPage } from '@pages/dashboard/AdminDashboardPage'
import { ProfessorDashboardPage } from '@pages/dashboard/ProfessorDashboardPage'
import { LoginPage } from '@pages/login/LoginPage'
import { SetPasswordPage } from '@pages/password/SetPasswordPage'
import { ProfessorsPage } from '@pages/professors/ProfessorsPage'
import { ProfilePage } from '@pages/profile/ProfilePage'

function HomeRedirect() {
  const { user } = useAuth()
  if (!user) return <Navigate to="/login" replace />
  return (
    <Navigate
      to={user.must_change_password ? '/set-password' : '/dashboard'}
      replace
    />
  )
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
      <Route
        element={
          user && !user.must_change_password ? (
            <AppShell />
          ) : user ? (
            <Navigate to="/set-password" replace />
          ) : (
            <Navigate to="/login" replace />
          )
        }
      >
        <Route path="/dashboard" element={<RoleDashboard />} />
        <Route
          path="/profile"
          element={
            user?.role === 'administrator' ? (
              <ProfilePage />
            ) : (
              <Navigate to="/dashboard" replace />
            )
          }
        />
        <Route
          path="/professors"
          element={
            user?.role === 'administrator' ? (
              <ProfessorsPage />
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
  if (user?.must_change_password) return <Navigate to="/set-password" replace />
  return user?.role === 'administrator' ? (
    <AdminDashboardPage />
  ) : (
    <ProfessorDashboardPage />
  )
}
