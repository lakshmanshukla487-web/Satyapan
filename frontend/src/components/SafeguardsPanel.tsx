import { CheckCircle2, LockKeyhole, RefreshCw, XCircle } from 'lucide-react'
import { spotcheck } from '../features/spotcheck'
import { useAsync } from '../hooks/useAsync'
import { Card, ErrorBox, Pill, SectionTitle, Spinner, btnGhost } from './ui'
import { fmtTime } from '../utils/format'

/** The privacy and human-review safeguards, each checked by the server at the moment this panel loads (not a description). */
export function SafeguardsPanel({ compact = false }: { compact?: boolean }) {
  const s = useAsync(() => spotcheck.safeguards(), [])
  return (
    <Card className="space-y-3">
      <SectionTitle hint="Each line is checked by the server right now; the evidence says how." right={<span className="flex items-center gap-2">{s.data && <Pill tone={s.data.all_ok ? 'green' : 'red'}>{s.data.all_ok ? 'all running' : 'attention'}</Pill>}<button className={btnGhost} aria-label="Check again" onClick={s.reload} disabled={s.refreshing}>{s.refreshing ? <Spinner /> : <RefreshCw className="h-4 w-4" />}</button></span>}>
        <span className="inline-flex items-center gap-2"><LockKeyhole className="h-4 w-4 text-brand-300" />Safeguards, checked live</span></SectionTitle>
      {s.error && !s.data && <ErrorBox message={s.error} onRetry={s.reload} />}
      {!s.data && !s.error && <Spinner />}
      {s.data && (
        <ul className={`grid gap-2 ${compact ? '' : 'md:grid-cols-2'}`}>
          {s.data.items.map((i) => (
            <li key={i.id} className="flex items-start gap-2 rounded-lg border border-white/[0.06] p-2.5 text-sm">
              {i.ok ? <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" /> : <XCircle className="mt-0.5 h-4 w-4 shrink-0 text-red-400" />}
              <span><span className="text-slate-200">{i.title}</span><span className="block text-xs text-slate-500">{i.evidence}</span></span>
            </li>))}
        </ul>)}
      {s.data && <p className="text-xs text-slate-500">Checked {fmtTime(s.data.checked_at)}.</p>}
    </Card>
  )
}
