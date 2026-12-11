
import { createContext, useContext } from 'react'

import type {
  User,
  LoginPayload,
  RegisterPayload
} from '../api/auth'

export interface AuthContextType {

  user: User | null

  loading: boolean

  login: (payload: LoginPayload) => Promise<void>

  register: (payload: RegisterPayload) => Promise<void>

  logout: () => Promise<void>
}

export const AuthContext =
  createContext<AuthContextType | null>(null)

export function useAuth() {

  const context = useContext(AuthContext)

  if (!context) {

    throw new Error(
      'useAuth must be used inside AuthProvider.'
    )
  }

  return context
}
