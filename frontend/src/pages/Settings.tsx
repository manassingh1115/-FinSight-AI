import { useState } from 'react'
import { useAuth } from '../auth/useAuth'
import { getAuthError } from '../api/auth'
import { accountApi } from '../api/account'

export default function Settings() {
  const { user, logout } = useAuth()
  const [name, setName] = useState('')
  const [current, setCurrent] = useState('')
  const [next, setNext] = useState('')
  const [revoke, setRevoke] = useState('')
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  async function run(action: () => Promise<unknown>, success: string, redirect = false) {
    setBusy(true); setError(''); setMessage('')
    try {
      await action()
      setMessage(success)
      if (redirect) window.location.replace('/login')
    } catch (err) { setError(getAuthError(err)) }
    finally { setBusy(false) }
  }
  if (!user) return null
  const input = 'w-full rounded border border-slate-700 bg-slate-950 p-3'
  const button = 'rounded bg-blue-600 px-4 py-2 disabled:opacity-50'
  const panel = 'space-y-4 rounded-xl border border-slate-800 bg-slate-900 p-6'
  return <div className="space-y-6">
    <h1 className="text-3xl font-bold">Account Settings</h1>
    {error && <p role="alert" className="text-red-400">{error}</p>}
    {message && <p role="status" className="text-green-400">{message}</p>}
    <form className={panel} onSubmit={e => { e.preventDefault(); void run(async () => { await accountApi.updateProfile(name || user.full_name); window.location.reload() }, 'Profile updated.') }}>
      <h2 className="text-xl font-semibold">Profile</h2>
      <p>{user.email}</p>
      <label className="block">Full name<input className={input} value={name || user.full_name} onChange={e => setName(e.target.value)} required minLength={2} maxLength={100}/></label>
      <button className={button} disabled={busy}>Save profile</button>
    </form>
    <form className={panel} onSubmit={e => { e.preventDefault(); void run(() => accountApi.changePassword(current, next), 'Password changed.', true) }}>
      <h2 className="text-xl font-semibold">Change password</h2>
      <label className="block">Current password<input className={input} type="password" autoComplete="current-password" value={current} onChange={e => setCurrent(e.target.value)} required/></label>
      <label className="block">New password<input className={input} type="password" autoComplete="new-password" value={next} onChange={e => setNext(e.target.value)} required minLength={12} maxLength={128}/></label>
      <button className={button} disabled={busy}>Change password</button>
    </form>
    <form className={panel} onSubmit={e => { e.preventDefault(); void run(() => accountApi.logoutAll(revoke), 'Refresh sessions revoked.', true) }}>
      <h2 className="text-xl font-semibold">Sign out all sessions</h2>
      <p>Existing access tokens may remain valid for up to 15 minutes.</p>
      <label className="block">Confirm password<input className={input} type="password" autoComplete="current-password" value={revoke} onChange={e => setRevoke(e.target.value)} required/></label>
      <button className={button} disabled={busy}>Revoke sessions</button>
    </form>
    <section className={panel}><h2 className="text-xl font-semibold">Current session</h2><button className={button} disabled={busy} onClick={() => void run(logout, 'Signed out.', true)}>Sign out</button></section>
  </div>
}
