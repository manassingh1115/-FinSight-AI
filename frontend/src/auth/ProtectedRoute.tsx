
import {
  Navigate,
  Outlet
} from 'react-router-dom'

import { LoaderCircle } from 'lucide-react'

import { useAuth } from './useAuth'

export default function ProtectedRoute() {

  const { user, loading } = useAuth()

  if (loading) {

    return (

      <div className="flex min-h-screen items-center justify-center bg-slate-950 text-white">

        <div className="text-center">

          <LoaderCircle
            size={40}
            className="mx-auto animate-spin text-blue-500"
          />

          <p className="mt-4 text-slate-400">
            Restoring your session...
          </p>

        </div>

      </div>
    )
  }

  if (!user) {

    return <Navigate to="/login" replace />
  }

  return <Outlet />
}
