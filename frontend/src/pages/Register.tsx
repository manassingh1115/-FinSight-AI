
import { useState } from 'react'
import type { FormEvent } from 'react'

import {
  Link,
  Navigate,
  useNavigate
} from 'react-router-dom'

import {
  Activity,
  Eye,
  EyeOff,
  LoaderCircle,
  CheckCircle2
} from 'lucide-react'

import { useAuth } from '../auth/useAuth'
import { getAuthError } from '../api/auth'

const inputClass =
  'mt-2 w-full rounded-lg border border-slate-700 bg-slate-950 px-4 py-3 text-white outline-none focus:border-blue-500'

export default function Register() {

  const { register, user, loading } = useAuth()

  const navigate = useNavigate()

  const [name, setName] = useState('')

  const [email, setEmail] = useState('')

  const [password, setPassword] = useState('')

  const [confirm, setConfirm] = useState('')

  const [visible, setVisible] = useState(false)

  const [pending, setPending] = useState(false)

  const [error, setError] = useState('')

  const validPassword =
    password.length >= 12 &&
    password.length <= 128 &&
    password.trim().length > 0

  async function handleSubmit(event: FormEvent) {

    event.preventDefault()

    setError('')

    if (!validPassword) {

      setError(
        'Password must contain 12 to 128 characters and cannot be blank.'
      )

      return
    }

    if (password !== confirm) {

      setError('Passwords do not match.')

      return
    }

    setPending(true)

    try {

      await register({
        full_name: name.trim(),
        email,
        password
      })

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

      <div className="w-full max-w-lg">

        <div className="mb-6 text-center">

          <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-blue-600">

            <Activity size={30} />

          </div>

          <h1 className="text-3xl font-bold">
            FinSight AI
          </h1>

          <p className="mt-2 text-sm text-slate-400">
            Create your financial intelligence workspace
          </p>

        </div>

        <form
          onSubmit={handleSubmit}
          className="space-y-4 rounded-2xl border border-slate-800 bg-slate-900 p-7"
        >

          <h2 className="text-2xl font-semibold">
            Create account
          </h2>

          {error && (

            <div
              role="alert"
              className="rounded-lg bg-red-500/10 p-3 text-sm text-red-400"
            >
              {error}
            </div>

          )}

          <label className="block text-sm text-slate-300">

            Full name

            <input
              value={name}
              onChange={e => setName(e.target.value)}
              autoComplete="name"
              required
              minLength={2}
              maxLength={100}
              className={inputClass}
              placeholder="Your full name"
            />

          </label>

          <label className="block text-sm text-slate-300">

            Email address

            <input
              type="email"
              value={email}
              onChange={e => setEmail(e.target.value)}
              autoComplete="email"
              required
              maxLength={254}
              className={inputClass}
              placeholder="you@example.com"
            />

          </label>

          <label className="block text-sm text-slate-300">

            Password

            <div className="relative">

              <input
                type={visible ? 'text' : 'password'}
                value={password}
                onChange={e => setPassword(e.target.value)}
                autoComplete="new-password"
                required
                minLength={12}
                maxLength={128}
                className={`${inputClass} pr-12`}
                placeholder="Create a strong password"
              />

              <button
                type="button"
                aria-label={visible ? 'Hide password' : 'Show password'}
                onClick={() => setVisible(!visible)}
                className="absolute right-4 top-5 text-slate-400"
              >

                {visible
                  ? <EyeOff size={18} />
                  : <Eye size={18} />}

              </button>

            </div>

          </label>

          <div className={`flex items-center gap-2 text-xs ${
            validPassword
              ? 'text-emerald-400'
              : 'text-slate-400'
          }`}>

            <CheckCircle2 size={15} />

            12–128 characters, preferably a long passphrase

          </div>

          <label className="block text-sm text-slate-300">

            Confirm password

            <input
              type={visible ? 'text' : 'password'}
              value={confirm}
              onChange={e => setConfirm(e.target.value)}
              autoComplete="new-password"
              required
              maxLength={128}
              className={inputClass}
              placeholder="Repeat your password"
            />

          </label>

          {confirm && (

            <p className={`text-xs ${
              password === confirm
                ? 'text-emerald-400'
                : 'text-red-400'
            }`}>

              {password === confirm
                ? 'Passwords match'
                : 'Passwords do not match'}

            </p>

          )}

          <button
            type="submit"
            disabled={
              pending ||
              loading ||
              !validPassword ||
              password !== confirm
            }
            className="flex w-full items-center justify-center gap-2 rounded-lg bg-blue-600 py-3 font-medium disabled:opacity-50"
          >

            {pending && (

              <LoaderCircle
                size={18}
                className="animate-spin"
              />

            )}

            {pending
              ? 'Creating account...'
              : 'Create Account'}

          </button>

          <p className="text-center text-sm text-slate-400">

            Already have an account?{' '}

            <Link
              to="/login"
              className="text-blue-400"
            >
              Sign in
            </Link>

          </p>

        </form>

      </div>

    </div>
  )
}
