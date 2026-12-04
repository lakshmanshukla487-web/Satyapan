import { useState, type FormEvent } from 'react'
import { Link, Navigate, useLocation } from 'react-router-dom'
import { LogIn } from 'lucide-react'
import { useAuth } from '../features/auth/AuthContext'
import { DEMO_ACCOUNTS, homeFor } from '../features/auth/authService'
import { ErrorBox, SimBanner, btnPrimary, inputCls } from '../components/ui'
import { AuthFrame } from '../components/AuthFrame'
import { env } from '../config/env'

export const field = `${inputCls} !mt-2 !py-3 normal-case tracking-normal text-[15px]`

export default function LoginPage() {
  const { user, login } = useAuth()
  const from = (useLocation().state as { from?: string } | null)?.from
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [err, setErr] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  if (user) return <Navigate to={from ?? homeFor(user.role)} replace />  // the route guard bounces a wrong-role target to the right dashboard
  const submit = async (e: FormEvent) => {
    e.preventDefault(); setErr(null); setBusy(true)
    try { await login(username.trim(), password) } catch (x) { setErr(x instanceof Error ? x.message : 'Sign-in failed.') } finally { setBusy(false) }
  }
  return (
    <AuthFrame eyebrow="Welcome back" title={<><span className="font-light">Sign </span><span className="font-extrabold">in</span></>}
      footer={<>New customer? <Link to="/register" className="font-medium text-brand-300 underline-offset-4 hover:underline">Create an account</Link>. Officer accounts are issued by an administrator.</>}>
      {env.useMocks && <SimBanner text={`Demo mode. ${DEMO_ACCOUNTS.map((a) => `${a.role}: ${a.username} / ${a.password}`).join('  |  ')}`} />}
      <form onSubmit={(e) => void submit(e)} className="space-y-5">
        <label className="block text-xs font-semibold uppercase tracking-[0.14em] text-slate-400">Username<input className={field} value={username} onChange={(e) => setUsername(e.target.value)} autoComplete="username" autoFocus required /></label>
        <label className="block text-xs font-semibold uppercase tracking-[0.14em] text-slate-400">Password<input className={field} type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" required /></label>
        {err && <ErrorBox message={err} />}
        <button className={`${btnPrimary} w-full !py-3`} disabled={busy || !username || !password}><LogIn className="h-4 w-4" />{busy ? 'Signing in…' : 'Sign in'}</button>
      </form>
    </AuthFrame>
  )
}
