import {
  createContext,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from 'react'

import { AUTH_SESSION_EXPIRED_EVENT, setAccessToken } from '@api/client'
import {
  getCurrentUser,
  login as loginUser,
  logout as logoutUser,
} from '@/auth/services'
import type { User } from '@/auth/types'

type AuthContextValue = {
  user: User | null
  loading: boolean
  refresh: () => Promise<void>
  login: (
    username: string,
    password: string,
    rememberMe: boolean,
  ) => Promise<User>
  logout: () => Promise<void>
}

// eslint-disable-next-line react-refresh/only-export-components
export const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)

  const refresh = async () => {
    try {
      setUser(await getCurrentUser())
    } catch {
      setUser(null)
    }
  }

  useEffect(() => {
    const handleExpiredSession = () => {
      setAccessToken(null)
      setUser(null)
    }
    window.addEventListener(AUTH_SESSION_EXPIRED_EVENT, handleExpiredSession)
    return () => {
      window.removeEventListener(
        AUTH_SESSION_EXPIRED_EVENT,
        handleExpiredSession,
      )
    }
  }, [])

  useEffect(() => {
    getCurrentUser()
      .then(setUser)
      .catch(() => setUser(null))
      .finally(() => setLoading(false))
  }, [])

  const login = async (
    username: string,
    password: string,
    rememberMe: boolean,
  ) => {
    const data = await loginUser(username, password, rememberMe)
    setUser(data)
    return data
  }

  const logout = async () => {
    try {
      await logoutUser()
    } finally {
      setUser(null)
    }
  }

  return (
    <AuthContext.Provider value={{ user, loading, refresh, login, logout }}>
      {children}
    </AuthContext.Provider>
  )
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth deve ser usado dentro de AuthProvider')
  return context
}
