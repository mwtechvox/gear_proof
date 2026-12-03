import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'
import { get, post } from '../../lib/api'
import type { User } from '../../types'

type Auth = { user: User | null; loading: boolean; signIn: (username: string, password: string) => Promise<void>; signOut: () => Promise<void> }
const AuthContext = createContext<Auth | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)
  useEffect(() => {
    get<User>('/api/auth/me/').then(setUser).catch(() => setUser(null)).finally(() => setLoading(false))
  }, [])
  async function signIn(username: string, password: string) { setUser(await post<User>('/api/auth/login/', { username, password })) }
  async function signOut() { await post('/api/auth/logout/', {}); setUser(null) }
  return <AuthContext.Provider value={{ user, loading, signIn, signOut }}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) throw new Error('AuthProvider missing')
  return context
}
