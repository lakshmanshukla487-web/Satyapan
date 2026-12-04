import { useEffect, type ReactNode } from 'react'
import { AlertTriangle, Inbox, Loader2, X } from 'lucide-react'
import type { RiskTier } from '../types'

/* ------------------------------------------------------------------ risk tier */
export const tierStyle: Record<RiskTier, string> = {
  GREEN: 'bg-emerald-500/10 text-emerald-300 border-emerald-400/30',
  AMBER: 'bg-amber-500/10 text-amber-300 border-amber-400/30',
  RED: 'bg-red-500/10 text-red-300 border-red-400/30',
  GREY: 'bg-slate-500/10 text-slate-300 border-slate-400/30',
}
const tierDot: Record<RiskTier, string> = { GREEN: 'bg-emerald-400', AMBER: 'bg-amber-400', RED: 'bg-red-400', GREY: 'bg-slate-400' }
export const TierBadge = ({ tier, large = false }: { tier: RiskTier; large?: boolean }) => (
  <span className={`inline-flex items-center gap-2 rounded-full border font-semibold tracking-wide ${large ? 'px-4 py-1.5 text-sm' : 'px-2.5 py-0.5 text-xs'} ${tierStyle[tier]}`}>
    <span className={`relative flex ${large ? 'h-2.5 w-2.5' : 'h-2 w-2'}`}>
      {tier === 'RED' && <span className={`absolute inline-flex h-full w-full animate-ring rounded-full ${tierDot[tier]}`} />}
      <span className={`relative inline-flex h-full w-full rounded-full ${tierDot[tier]}`} />
    </span>{tier}
  </span>
)

/* ------------------------------------------------------------------ small pieces */
type Tone = 'slate' | 'cyan' | 'red' | 'amber' | 'green'
export const Pill = ({ children, tone = 'slate' }: { children: ReactNode; tone?: Tone }) => {
  const t = {
    slate: 'text-slate-300 border-white/10 bg-white/5', cyan: 'text-cyan-300 border-cyan-400/30 bg-cyan-400/10', red: 'text-red-300 border-red-400/30 bg-red-400/10',
    amber: 'text-amber-300 border-amber-400/30 bg-amber-400/10', green: 'text-emerald-300 border-emerald-400/30 bg-emerald-400/10',
  }[tone]
  return <span className={`inline-flex items-center gap-1 whitespace-nowrap rounded-full border px-2.5 py-0.5 text-xs font-medium ${t}`}>{children}</span>
}
export const Card = ({ children, className = '' }: { children: ReactNode; className?: string }) => (
  <section className={`glass-card glass-rim min-w-0 rounded-[22px] p-5 transition-[border-color,box-shadow,transform] duration-300 sm:p-6 ${className}`}>{children}</section>
)
export const SectionTitle = ({ children, hint, right }: { children: ReactNode; hint?: string; right?: ReactNode }) => (
  <div className="mb-4 flex flex-wrap items-start justify-between gap-3"><div className="min-w-0"><h2 className="flex items-center gap-2 font-display text-[15px] font-semibold tracking-tight text-white before:h-3.5 before:w-[3px] before:shrink-0 before:rounded-full before:bg-brand-400">{children}</h2>{hint && <p className="mt-1 max-w-2xl text-xs leading-relaxed text-slate-500">{hint}</p>}</div>{right}</div>
)
/** Editorial page heading: eyebrow, large display title, short lead, actions on the right. */
export const PageHeader = ({ eyebrow, title, lead, actions, icon }: { eyebrow?: ReactNode; title: ReactNode; lead?: ReactNode; actions?: ReactNode; icon?: ReactNode }) => (
  <div className="flex flex-wrap items-end justify-between gap-x-6 gap-y-4 border-b border-white/[0.07] pb-6">
    <div className="min-w-0 max-w-3xl">
      {eyebrow && <p className="eyebrow mb-3">{eyebrow}</p>}
      <h1 className="page-title flex items-center gap-3">{icon}<span className="min-w-0">{title}</span></h1>
      {lead && <div className="page-lead">{lead}</div>}
    </div>
    {actions && <div className="flex flex-wrap items-center gap-3">{actions}</div>}
  </div>
)
export const Stat = ({ label, value, tone = 'slate', hint }: { label: string; value: ReactNode; tone?: Tone; hint?: string }) => {
  const c = { slate: 'text-white', cyan: 'text-cyan-300', red: 'text-red-300', amber: 'text-amber-300', green: 'text-emerald-300' }[tone]
  const bar = { slate: 'bg-white/15', cyan: 'bg-brand-400', red: 'bg-red-400', amber: 'bg-amber-400', green: 'bg-emerald-400' }[tone]
  return (
    <Card className="group relative overflow-hidden !p-5 hover:-translate-y-0.5 hover:border-white/15 hover:shadow-lift">
      <span aria-hidden className={`absolute left-0 top-5 h-8 w-[3px] rounded-r-full ${bar}`} />
      <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-500">{label}</p>
      <p className={`mt-3 font-display text-4xl font-semibold tabular-nums tracking-tight ${c}`}>{value}</p>
      {hint && <p className="mt-1 text-xs text-slate-500">{hint}</p>}
    </Card>
  )
}
export const Spinner = ({ className = 'h-4 w-4' }: { className?: string }) => <Loader2 className={`animate-spin ${className}`} aria-hidden />
export const Loading = () => <div role="status" className="flex items-center gap-3 p-6 text-sm text-slate-400"><span className="relative grid h-5 w-5 place-items-center"><span className="absolute inset-0 rounded-full border-2 border-white/10" /><span className="absolute inset-0 animate-spin rounded-full border-2 border-transparent border-t-brand-400" /></span>Loading…</div>
export const ErrorBox = ({ message, onRetry }: { message: string; onRetry?: () => void }) => (
  <div role="alert" className="flex animate-fadeIn items-start gap-3 rounded-2xl border border-red-400/25 bg-red-500/[0.08] p-4 text-sm text-red-200"><AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" /><div><p>{message}</p>{onRetry && <button onClick={onRetry} className="mt-2 underline">Try again</button>}</div></div>
)
export const Empty = ({ title, hint }: { title: string; hint?: string }) => <div className="flex flex-col items-center gap-3 p-10 text-center text-slate-400"><span className="grid h-14 w-14 place-items-center rounded-full border border-white/10 bg-white/[0.03]"><Inbox className="h-6 w-6 text-slate-500" /></span><p className="font-display font-semibold text-slate-200">{title}</p>{hint && <p className="max-w-sm text-sm">{hint}</p>}</div>
export const SimBanner = ({ text }: { text: string }) => <div className="rounded-2xl border border-brand-400/25 bg-brand-400/[0.08] px-4 py-2.5 text-sm text-brand-200">{text}</div>

/* ------------------------------------------------------------------ buttons and inputs */
export const btn = 'inline-flex min-h-[40px] items-center justify-center gap-2 rounded-full px-5 py-2 text-sm font-semibold tracking-[0.01em] transition-all duration-200 active:scale-[0.98] disabled:cursor-not-allowed disabled:opacity-45 disabled:active:scale-100'
export const btnPrimary = `${btn} bg-brand-400 bg-[linear-gradient(180deg,rgba(255,255,255,0.28),rgba(255,255,255,0)_55%)] text-ink-950 shadow-[inset_0_1px_0_rgba(255,255,255,0.45),0_10px_30px_-12px_rgba(240,120,85,0.6)] hover:-translate-y-px hover:bg-brand-300 disabled:hover:translate-y-0 disabled:hover:bg-brand-400`
export const btnGhost = `${btn} glass-chip text-slate-100 hover:text-white`
export const btnSuccess = `${btn} bg-emerald-400 text-ink-950 hover:bg-emerald-300`
export const btnDanger = `${btn} border border-red-400/40 bg-red-500/10 text-red-200 hover:border-red-400/60 hover:bg-red-500/20`
export const inputCls = 'mt-1.5 w-full rounded-xl border border-white/[0.12] bg-ink-950/55 shadow-[inset_0_1px_2px_rgba(0,0,0,0.35)] px-3.5 py-2.5 text-sm text-white placeholder:text-slate-600 transition-[border-color,box-shadow] duration-200 hover:border-white/20 focus:border-brand-400/70 focus:outline-none focus:ring-4 focus:ring-brand-400/10'

/* ------------------------------------------------------------------ modal (focus-trapped enough for a confirm box: Esc closes) */
export function Modal({ open, title, onClose, children }: { open: boolean; title: string; onClose: () => void; children: ReactNode }) {
  useEffect(() => {
    if (!open) return
    const h = (e: KeyboardEvent) => { if (e.key === 'Escape') onClose() }
    window.addEventListener('keydown', h)
    return () => window.removeEventListener('keydown', h)
  }, [open, onClose])
  if (!open) return null
  return (
    <div className="fixed inset-0 z-50 grid animate-fadeIn place-items-center bg-[#0b0f10]/75 p-4 backdrop-blur-sm" onMouseDown={(e) => { if (e.target === e.currentTarget) onClose() }}>
      <div role="dialog" aria-modal="true" aria-label={title} className="glass glass-rim w-full max-w-md animate-fadeUp rounded-[24px] p-6">
        <div className="mb-4 flex items-center justify-between gap-3"><h2 className="font-display text-xl font-semibold text-white">{title}</h2><button onClick={onClose} aria-label="Close" className="glass-chip grid h-8 w-8 place-items-center rounded-full text-slate-300 hover:text-white"><X className="h-4 w-4" /></button></div>
        {children}
      </div>
    </div>
  )
}
