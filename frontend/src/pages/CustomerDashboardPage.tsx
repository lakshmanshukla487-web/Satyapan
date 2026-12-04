import { Link } from 'react-router-dom'
import { FileText, RefreshCw, ScanFace, ShieldCheck, UserCheck } from 'lucide-react'
import { service } from '../features/services'
import { useAuth } from '../features/auth/AuthContext'
import { useAsync } from '../hooks/useAsync'
import { Card, Empty, ErrorBox, Loading, PageHeader, Pill, SectionTitle, btnGhost, btnPrimary } from '../components/ui'
import { fmtTime } from '../utils/format'
import type { SessionStatus } from '../types'

// Plain-language status. A customer never sees risk scores or the reviewer's assessment.
const label: Record<SessionStatus, { text: string; tone: 'cyan' | 'green' | 'slate' | 'amber' }> = {
  in_progress: { text: 'In progress', tone: 'cyan' },
  awaiting_review: { text: 'Submitted for officer review', tone: 'amber' },
  reviewed: { text: 'Reviewed', tone: 'green' },
  abandoned: { text: 'Not completed', tone: 'slate' },
  terminated: { text: 'Ended. We will complete it another way', tone: 'slate' },
}

export default function CustomerDashboardPage() {
  const { user } = useAuth()
  const { data, error, loading, refreshing, reload } = useAsync(() => service.listMySessions(), [])
  const rows = data ?? []
  return (
    <div className="space-y-6">
      <PageHeader eyebrow="My dashboard" title={<><span className="font-light">Welcome, </span><span className="font-extrabold">{user?.username}</span></>} lead="Your identity verification sessions."
        actions={<><button className={btnGhost} onClick={reload} disabled={refreshing}><RefreshCw className={`h-4 w-4 ${refreshing ? 'animate-spin' : ''}`} />Refresh</button><Link to="/verify" className={btnPrimary}><ShieldCheck className="h-4 w-4" />Start new verification</Link></>} />
      <div className="grid gap-4 sm:grid-cols-3">
        {([[FileText, '1. Officer approval and documents', 'An officer approves your request. Then upload the documents needed to open an account in India: PAN, one proof of identity and address (Aadhaar, passport, driving licence or voter ID), and your details.'], [ScanFace, '2. Photo and live check', 'Take a close-up starting photo, then allow your camera and microphone and follow the prompts for as long as the check runs. The officer may ask to see and talk to you.'], [UserCheck, '3. Officer review', 'A person reviews the result and decides. Video and audio are analysed and not stored; only results are kept.']] as const).map(([Icon, t, d]) => (
          <Card key={t} className="group relative overflow-hidden hover:-translate-y-0.5 hover:border-brand-400/30 hover:shadow-lift"><span aria-hidden className="absolute -right-2 -top-5 font-display text-8xl font-extrabold text-white/[0.035] transition-colors group-hover:text-brand-400/10">{t.slice(0, 1).padStart(2, '0')}</span><span className="relative mb-6 grid h-11 w-11 place-items-center rounded-full border border-brand-400/40 bg-brand-400/10"><Icon className="h-5 w-5 text-brand-300" /></span><p className="relative text-[11px] font-semibold uppercase tracking-[0.2em] text-brand-300">Step {t.slice(0, 1)}</p><h2 className="relative mt-1 font-display text-lg font-semibold text-white">{t.slice(3)}</h2><p className="relative mt-2 text-sm leading-relaxed text-slate-400">{d}</p></Card>))}
      </div>
      {error && <ErrorBox message={error} onRetry={reload} />}
      {loading && !data ? <Loading /> : data && (
        <Card>
          <SectionTitle hint={rows.length ? `${rows.length} session${rows.length === 1 ? '' : 's'}` : undefined}>My sessions</SectionTitle>
          {rows.length === 0 ? <Empty title="No verifications yet" hint="Start a new verification to see it here." /> : (
            <div className="overflow-x-auto"><table className="w-full text-left text-sm"><thead><tr><th className="p-3">Session</th><th className="p-3">Started</th><th className="p-3">Status</th></tr></thead>
              <tbody>{rows.map((s) => <tr key={s.id} className="border-t border-white/[0.07] hover:bg-white/[0.025]"><td className="p-3 font-mono text-xs text-slate-300">{s.id}</td><td className="whitespace-nowrap p-3">{fmtTime(s.startedAt)}</td><td className="p-2">{s.approval === 'pending' && s.status === 'in_progress' ? <Pill tone="amber">Waiting for an officer to approve</Pill> : s.approval === 'rejected' || s.approval === 'expired' ? <Pill tone="slate">Not taken forward</Pill> : <Pill tone={label[s.status].tone}>{label[s.status].text}</Pill>}</td></tr>)}</tbody></table></div>)}
        </Card>)}
    </div>
  )
}
