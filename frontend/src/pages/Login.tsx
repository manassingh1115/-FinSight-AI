
import { useState } from 'react'
import type { FormEvent } from 'react'

import {
  Link,
  Navigate,
  useNavigate
} from 'react-router-dom'

import {
  Activity,
  Mail,
  LockKeyhole,
  Eye,
  EyeOff,
  ShieldCheck,
  LoaderCircle
} from 'lucide-react'

import { useAuth } from '../auth/useAuth'
import { getAuthError } from '../api/auth'

export default function Login() {

  const { login, user, loading } = useAuth()

  const navigate = useNavigate()

  const [email, setEmail] = useState('')

  const [password, setPassword] = useState('')

  const [visible, setVisible] = useState(false)

  const [pending, setPending] = useState(false)

  const [error, setError] = useState('')

  async function handleSubmit(event: FormEvent) {

    event.preventDefault()

    setError('')
    setPending(true)

    try {

      await login({ email, password })

      navigate('/', { replace: true })

    } catch (error) {

      setError(getAuthError(error))

    } finally {

      setPending(false)
    }
  }

  if (!loading && user) {

    return <Navigate to="/" replace />
  }

  return (

    <div className="flex min-h-screen items-center justify-center bg-slate-950 p-5 text-white">

      <div className="w-full max-w-md">

        <div className="mb-8 text-center">

          <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-2xl bg-blue-600">

            <Activity size={34} />

          </div>

          <h1 className="text-3xl font-bold">
            FinSight AI
          </h1>

          <p className="mt-2 text-sm text-slate-400">
            AI-Powered Financial Intelligence
          </p>

        </div>

        <form
          onSubmit={handleSubmit}
          className="space-y-5 rounded-2xl border border-slate-800 bg-slate-900 p-7"
        >

          <div>

            <h2 className="text-2xl font-semibold">
              Welcome back
            </h2>

            <p className="mt-2 text-sm text-slate-400">
              Sign in to your intelligence workspace.
            </p>

          </div>

          {error && (

            <div
              role="alert"
              className="rounded-lg bg-red-500/10 p-3 text-sm text-red-400"
            >
              {error}
            </div>

          )}

          <label className="block">

            <span className="text-sm text-slate-300">
              Email address
            </span>

            <div className="mt-2 flex items-center gap-3 rounded-lg border border-slate-700 bg-slate-950 px-3">

              <Mail size={18} className="text-slate-500" />

              <input
                type="email"
                value={email}
                onChange={e => setEmail(e.target.value)}
                autoComplete="email"
                required
                maxLength={254}
                placeholder="you@example.com"
                className="w-full bg-transparent py-3 outline-none"
              />

            </div>

          </label>

          <label className="block">

            <span className="text-sm text-slate-300">
              Password
            </span>

            <div className="mt-2 flex items-center gap-3 rounded-lg border border-slate-700 bg-slate-950 px-3">

              <LockKeyhole
                size={18}
                className="text-slate-500"
              />

              <input
                type={visible ? 'text' : 'password'}
                value={password}
                onChange={e => setPassword(e.target.value)}
                autoComplete="current-password"
                required
                maxLength={128}
                placeholder="Enter your password"
                className="min-w-0 flex-1 bg-transparent py-3 outline-none"
              />

              <button
                type="button"
                aria-label={visible ? 'Hide password' : 'Show password'}
                onClick={() => setVisible(!visible)}
                className="text-slate-400"
              >

                {visible
                  ? <EyeOff size={18} />
                  : <Eye size={18} />}

              </button>

            </div>

          </label>

          <button
            type="submit"
            disabled={pending || loading}
            className="flex w-full items-center justify-center gap-2 rounded-lg bg-blue-600 py-3 font-medium hover:bg-blue-500 disabled:opacity-50"
          >

            {pending && (
              <LoaderCircle
                size={18}
                className="animate-spin"
              />
            )}

            {pending ? 'Signing in...' : 'Sign In'}

          </button>

          <p className="text-center text-sm text-slate-400">

            New to FinSight AI?{' '}

            <Link
              to="/register"
              className="font-medium text-blue-400"
            >
              Create account
            </Link>

          </p>

        </form>

        <div className="mt-6 flex items-center justify-center gap-2 text-xs text-slate-500">

          <ShieldCheck size={16} />

          Secure password hashing and session authentication

        </div>

      </div>

    </div>
  )
}
