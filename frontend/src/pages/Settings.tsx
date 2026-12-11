
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'

import {
  UserCircle,
  ShieldCheck,
  LogOut
} from 'lucide-react'

import { useAuth } from '../auth/useAuth'
import { getAuthError } from '../api/auth'

export default function Settings() {

  const { user, logout } = useAuth()

  const navigate = useNavigate()

  const [pending, setPending] = useState(false)

  const [error, setError] = useState('')

  async function handleLogout() {

    setPending(true)
    setError('')

    try {

      await logout()

      navigate('/login', { replace: true })

    } catch (error) {

      setError(getAuthError(error))

    } finally {

      setPending(false)
    }
  }

  if (!user) {
    return null
  }

  const details = [
    ['Full name', user.full_name],
    ['Email address', user.email],
    ['Account status', user.is_active ? 'Active' : 'Inactive'],
    [
      'Member since',
      new Date(user.created_at).toLocaleDateString('en-IN')
    ],
    [
      'Last login',
      user.last_login
        ? new Date(user.last_login).toLocaleString('en-IN')
        : 'Unavailable'
    ]
  ]

  return (

    <div className="space-y-6">

      <h1 className="text-3xl font-bold">
        Account Settings
      </h1>

      <section className="rounded-xl border border-slate-800 bg-slate-900 p-6">

        <div className="flex items-center gap-4">

          <UserCircle
            size={58}
            className="text-blue-400"
          />

          <div>

            <h2 className="text-xl font-semibold">
              {user.full_name}
            </h2>

            <p className="text-slate-400">
              {user.email}
            </p>

          </div>

        </div>

        <div className="mt-6 divide-y divide-slate-800">

          {details.map(([label, value]) => (

            <div
              key={label}
              className="flex flex-wrap justify-between gap-3 py-4"
            >

              <span className="text-slate-400">
                {label}
              </span>

              <span>{value}</span>

            </div>

          ))}

        </div>

      </section>

      <section className="rounded-xl border border-slate-800 bg-slate-900 p-6">

        <div className="flex items-center gap-3">

          <ShieldCheck className="text-emerald-400" />

          <h2 className="text-xl font-semibold">
            Session Security
          </h2>

        </div>

        <div className="mt-4 space-y-3 text-sm text-slate-400">

          <p>Password hashing: Argon2id</p>

          <p>Access token lifetime: 15 minutes</p>

          <p>Refresh token storage: HttpOnly cookie</p>

          <p>Refresh session lifetime: 7 days</p>

        </div>

      </section>

      <section className="rounded-xl border border-slate-800 bg-slate-900 p-6">

        <h2 className="text-xl font-semibold">
          Sign out
        </h2>

        <p className="mt-2 text-sm text-slate-400">
          End your current browser session.
        </p>

        {error && (

          <p role="alert" className="mt-3 text-red-400">
            {error}
          </p>

        )}

        <button
          onClick={handleLogout}
          disabled={pending}
          className="mt-5 flex items-center gap-2 rounded-lg bg-red-600 px-5 py-3 disabled:opacity-50"
        >

          <LogOut size={18} />

          {pending ? 'Signing out...' : 'Sign Out'}

        </button>

      </section>

    </div>
  )
}
