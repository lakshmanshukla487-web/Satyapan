import { useState, type FormEvent } from 'react'
import { Link, Navigate } from 'react-router-dom'
import { UserPlus } from 'lucide-react'
import { useAuth } from '../features/auth/AuthContext'
import { homeFor } from '../features/auth/authService'
import { ErrorBox, btnPrimary } from '../components/ui'
import { AuthFrame } from '../components/AuthFrame'
import { field } from './LoginPage'

export default function RegisterPage() {
  const { user, register } = useAuth()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [again, setAgain] = useState('')
  const [err, setErr] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  if (user) return <Navigate to={homeFor(user.role)} replace />
  const submit = async (e: FormEvent) => {
    e.preventDefault(); setErr(null)
    if (password !== again) return setErr('The two passwords do not match.')
    setBusy(true)
    try { await register(username.trim(), password) } catch (x) { setErr(x instanceof Error ? x.message : 'Could not create the account.') } finally { setBusy(false) }
  }
  return (
    <AuthFrame eyebrow="Customers" title={<><span className="font-light">Create a </span><span className="font-extrabold">customer account</span></>}
      footer={<>Already registered? <Link to="/login" className="font-medium text-brand-300 underline-offset-4 hover:underline">Sign in</Link></>}>
      <form onSubmit={(e) => void submit(e)} className="space-y-4">
        <label className="block text-xs font-semibold uppercase tracking-[0.14em] text-slate-400">Username<input className={field} value={username} onChange={(e) => setUsername(e.target.value)} autoComplete="username" minLength={3} maxLength={30} pattern="[A-Za-z0-9_.\-]+" title="Letters, digits, dots, dashes and underscores" autoFocus required /></label>
        <label className="block text-xs font-semibold uppercase tracking-[0.14em] text-slate-400">Password<input className={field} type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="new-password" minLength={8} required /><span className="mt-1.5 block text-xs normal-case tracking-normal text-slate-500">At least 8 characters; not a common or all-numeric password.</span></label>
        <label className="block text-xs font-semibold uppercase tracking-[0.14em] text-slate-400">Repeat password<input className={field} type="password" value={again} onChange={(e) => setAgain(e.target.value)} autoComplete="new-password" required /></label>
        {err && <ErrorBox message={err} />}
        <button className={`${btnPrimary} w-full !py-3`} disabled={busy || !username || !password}><UserPlus className="h-4 w-4" />{busy ? 'Creating…' : 'Create account'}</button>
      </form>
    </AuthFrame>
  )
}
