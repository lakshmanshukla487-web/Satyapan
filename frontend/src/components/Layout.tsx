import { useEffect, useRef, useState } from 'react'
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { LogOut, Menu, X } from 'lucide-react'
import { LogoMark, Wordmark } from './BrandLogo'
import { env } from '../config/env'
import { useAuth } from '../features/auth/AuthContext'
import { Pill } from './ui'
import type { Role } from '../types'

const nav: Record<Role | 'anon', readonly (readonly [string, string])[]> = {
  anon: [['/', 'Home'], ['/login', 'Sign in']],
  customer: [['/dashboard', 'My dashboard'], ['/verify', 'Verify']],
  officer: [['/officer', 'Review console'], ['/spot-check', 'Spot check'], ['/accuracy', 'Accuracy']],
  developer: [['/developer', 'Model test lab']],
}

export function Logo({ compact = false }: { compact?: boolean }) {
  return (
    <Link to="/" className="group flex items-center gap-3 text-white" aria-label="Satyapan home">
      <LogoMark size={34} className="shrink-0 transition-transform duration-300 group-hover:rotate-[8deg]" />
      {!compact && <><span aria-hidden className="hidden h-7 w-px bg-white/15 sm:block" /><Wordmark height={19} tagline={false} className="hidden sm:block" /><Wordmark height={16} tagline={false} className="sm:hidden" /></>}
    </Link>
  )
}

export function Layout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const { pathname } = useLocation()
  const items = nav[user?.role ?? 'anon']
  const [open, setOpen] = useState(false)
  const pageRef = useRef<HTMLDivElement>(null)

  // Close the mobile drawer on navigation; fade the new page in (opacity only, so fixed-position dialogs inside pages are unaffected
  // and the routed element is not remounted).
  useEffect(() => {
    setOpen(false)
    const el = pageRef.current
    if (!el?.animate || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
    // Starts partly visible, so content never stays hidden if a browser pauses animations (background tab, print, capture).
    const a = el.animate([{ opacity: 0.35 }, { opacity: 1 }], { duration: 320, easing: 'ease-out' })
    return () => a.cancel()
  }, [pathname])
  useEffect(() => {
    if (!open) return
    const h = (e: KeyboardEvent) => { if (e.key === 'Escape') setOpen(false) }
    window.addEventListener('keydown', h)
    return () => window.removeEventListener('keydown', h)
  }, [open])

  const signOut = () => { logout(); navigate('/login') }
  const roleTone = user?.role === 'officer' ? 'cyan' : user?.role === 'developer' ? 'amber' : 'slate'

  return (
    <div className="min-h-screen p-2 sm:p-4 lg:p-6">
      <div className="shell-surface relative mx-auto flex min-h-[calc(100vh-1rem)] max-w-[1560px] flex-col rounded-[20px] shadow-shell sm:min-h-[calc(100vh-2rem)] sm:rounded-[28px] lg:min-h-[calc(100vh-3rem)] lg:rounded-[34px]">
        {/* Static ambient light behind the glass surfaces (plain gradients: painted once, nothing moves on scroll). */}
        <div aria-hidden className="pointer-events-none absolute inset-0 overflow-hidden rounded-[inherit]">
          <div className="ambient-blob left-[-10%] top-[760px] h-[620px] w-[620px] bg-[radial-gradient(closest-side,rgba(240,120,85,0.16),transparent)]" />
          <div className="ambient-blob right-[-12%] top-[max(28%,1300px)] h-[720px] w-[720px] bg-[radial-gradient(closest-side,rgba(199,164,140,0.12),transparent)]" />
          <div className="ambient-blob bottom-[-10%] left-[20%] h-[680px] w-[680px] bg-[radial-gradient(closest-side,rgba(240,120,85,0.09),transparent)]" />
        </div>

        <header className="sticky top-0 z-40 px-2 pt-2 sm:px-4 sm:pt-3 lg:px-8">
          <div className={`glass glass-rim mx-auto max-w-7xl ${open ? 'rounded-[24px]' : 'rounded-[24px] md:rounded-full'}`}>
          <div className="grid grid-cols-[1fr_auto] items-center gap-4 py-2.5 pl-3 pr-2.5 sm:pl-5 md:grid-cols-[1fr_auto_1fr]">
            <div className="flex items-center gap-4">
              <button type="button" onClick={() => setOpen((v) => !v)} aria-expanded={open} aria-controls="mobile-nav" aria-label={open ? 'Close menu' : 'Open menu'}
                className="glass-chip grid h-9 w-9 place-items-center rounded-full text-slate-200 md:hidden">
                {open ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
              </button>
              <Logo />
            </div>

            <nav aria-label="Main" className="hidden items-center gap-1 md:flex">
              {items.map(([to, label]) => <NavLink key={to} to={to} end={to === '/'} className={({ isActive }) => `nav-pill ${isActive ? 'active' : ''}`}>{label}</NavLink>)}
            </nav>

            <div className="flex items-center justify-end gap-2 sm:gap-2.5">
              {user ? <>
                <span className="hidden items-center gap-2.5 lg:flex">
                  <span className="text-sm font-medium text-slate-200">{user.username}</span>
                  <Pill tone={roleTone}>{user.role}</Pill>
                </span>
                <span title={user.username} className="glass-chip grid h-9 w-9 place-items-center rounded-full font-display text-sm font-bold uppercase text-white">{user.username.slice(0, 1)}</span>
                <button onClick={signOut} title="Sign out" className="glass-chip hidden h-9 items-center gap-1.5 rounded-full px-3.5 text-sm text-slate-200 hover:text-white sm:inline-flex"><LogOut className="h-4 w-4" /><span className="hidden xl:inline">Sign out</span></button>
              </> : <span className="hidden pr-3 text-[11px] font-semibold uppercase tracking-[0.2em] text-slate-400 lg:inline">Video KYC co-pilot</span>}
            </div>
          </div>

          {/* Mobile drawer: same destinations as the desktop nav. */}
          {open && (
            <div id="mobile-nav" className="animate-slideDown border-t border-white/10 px-4 pb-5 pt-2 md:hidden">
              <nav aria-label="Main (mobile)" className="flex flex-col">
                {items.map(([to, label], i) => (
                  <NavLink key={to} to={to} end={to === '/'} className={({ isActive }) => `flex items-center gap-4 border-b border-white/[0.06] py-4 font-display text-2xl font-semibold tracking-tight transition-colors ${isActive ? 'text-white' : 'text-slate-500 hover:text-slate-200'}`}>
                    {({ isActive }) => <><span className={`font-sans text-xs font-semibold tabular-nums ${isActive ? 'text-brand-400' : 'text-slate-600'}`}>{String(i + 1).padStart(2, '0')}</span>{label}</>}
                  </NavLink>))}
              </nav>
              {user && <div className="mt-4 flex items-center justify-between gap-3">
                <span className="flex items-center gap-2 text-sm text-slate-300">{user.username}<Pill tone={roleTone}>{user.role}</Pill></span>
                <button onClick={signOut} className="glass-chip inline-flex h-10 items-center gap-2 rounded-full px-4 text-sm text-slate-200"><LogOut className="h-4 w-4" />Sign out</button>
              </div>}
            </div>)}
          </div>
          {env.useMocks && <div className="mx-auto mt-2 max-w-7xl rounded-full bg-brand-400/15 px-4 py-1.5 text-center text-xs text-brand-200">Mock mode: all sessions, signals, accounts and verification results are simulated.</div>}
        </header>

        <main className="relative mx-auto w-full max-w-7xl flex-1 px-4 py-8 sm:px-6 sm:py-10 lg:px-10">
          <div ref={pageRef}><Outlet /></div>
        </main>

        <footer className="relative border-t border-white/[0.06] px-4 py-5 sm:px-6 lg:px-10">
          <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-2 text-center text-xs text-slate-500 sm:flex-row sm:text-left">
            <span className="flex items-center gap-3"><LogoMark size={28} /><Wordmark height={30} /></span>
            <span>Satyapan assists human review and does not independently establish fraud. A person makes every decision.</span>
          </div>
        </footer>
      </div>
    </div>
  )
}
