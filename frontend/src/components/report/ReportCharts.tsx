import { useState, type ReactNode } from 'react'
import { Area, AreaChart, CartesianGrid, Cell, Pie, PieChart, ReferenceLine, ResponsiveContainer, Scatter, ScatterChart, Tooltip, XAxis, YAxis, ZAxis } from 'recharts'
import type { Family, FamilyStatus, Reason, RiskTier, SessionReport } from '../../types'

/** Status colours used by every report chart (same meaning as the tier badges). */
export const STATUS = { green: '#82CBA8', amber: '#E8B65A', red: '#EF6B6B', grey: '#7F8786', coral: '#F47A59', ivory: '#F4EEE7' }
export const TIER_COLOR: Record<RiskTier, string> = { GREEN: STATUS.green, AMBER: STATUS.amber, RED: STATUS.red, GREY: STATUS.grey }
const FAM_COLOR: Record<FamilyStatus, string> = { green: STATUS.green, amber: STATUS.amber, red: STATUS.red, grey: STATUS.grey }

const tooltipStyle = { background: 'rgba(17,22,23,0.92)', border: '1px solid rgba(255,255,255,0.14)', borderRadius: 14, boxShadow: '0 12px 30px -12px rgba(0,0,0,.7)', color: '#F4F1EB', fontSize: 12, padding: '8px 12px' }
const fmt = (n: number | null | undefined, d = 2) => (n === null || n === undefined ? 'n/a' : n.toFixed(d))

/** A small glass tile used for the "at a glance" row. */
export function ChartTile({ title, hint, children, className = '' }: { title: string; hint?: string; children: ReactNode; className?: string }) {
  return (
    <section className={`glass-card glass-rim min-w-0 rounded-[22px] p-5 ${className}`}>
      <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-500">{title}</p>
      {hint && <p className="mt-1 text-xs text-slate-500">{hint}</p>}
      <div className="mt-3">{children}</div>
    </section>
  )
}

function Legend({ items, active, onHover }: { items: { key: string; label: string; value: number; color: string }[]; active?: string | null; onHover?: (k: string | null) => void }) {
  return (
    <ul className="space-y-1 text-[13px]">
      {items.map((i) => (
        <li key={i.key} onMouseEnter={() => onHover?.(i.key)} onMouseLeave={() => onHover?.(null)}
          className={`flex items-center justify-between gap-3 rounded-lg px-2 py-1 transition-colors ${active === i.key ? 'bg-white/[0.06]' : ''}`}>
          <span className="flex min-w-0 items-center gap-2 text-slate-300"><span className="h-2.5 w-2.5 shrink-0 rounded-full" style={{ background: i.color }} />{i.label}</span>
          <span className="font-display font-semibold tabular-nums text-white">{i.value}</span>
        </li>))}
    </ul>
  )
}

/** Donut with a centre label and an interactive legend (hover a slice or a legend row). */
export function Donut({ data, center, sub }: { data: { key: string; label: string; value: number; color: string }[]; center: ReactNode; sub?: string }) {
  const [active, setActive] = useState<string | null>(null)
  const total = data.reduce((a, b) => a + b.value, 0)
  const shown = total ? data.filter((d) => d.value > 0) : [{ key: 'none', label: 'None', value: 1, color: 'rgba(255,255,255,0.08)' }]
  return (
    <div className="grid grid-cols-[112px_1fr] items-center gap-3">
      <div className="relative h-[112px] w-[112px]">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie data={shown} dataKey="value" nameKey="label" innerRadius={37} outerRadius={53} paddingAngle={total > 1 ? 3 : 0} stroke="none" startAngle={90} endAngle={-270}
              isAnimationActive onMouseEnter={(_, i) => setActive(shown[i]?.key ?? null)} onMouseLeave={() => setActive(null)}>
              {shown.map((d) => <Cell key={d.key} fill={d.color} opacity={active && active !== d.key ? 0.35 : 1} style={{ transition: 'opacity .2s', outline: 'none' }} />)}
            </Pie>
          </PieChart>
        </ResponsiveContainer>
        <div className="pointer-events-none absolute inset-0 grid place-items-center text-center">
          <div><p className="font-display text-xl font-extrabold leading-none text-white">{center}</p>{sub && <p className="mt-1 text-[10px] uppercase tracking-[0.14em] text-slate-500">{sub}</p>}</div>
        </div>
      </div>
      <Legend items={data} active={active} onHover={setActive} />
    </div>
  )
}

/** Overall colour: how the evidence families split by colour, with the session's tier in the centre. */
export function FamiliesDonut({ families, tier }: { families: Family[]; tier: RiskTier }) {
  const count = (s: FamilyStatus) => families.filter((f) => f.status === s).length
  return <Donut center={<span style={{ color: TIER_COLOR[tier] }}>{tier}</span>} sub={`${families.length} checks`}
    data={[{ key: 'green', label: 'Green', value: count('green'), color: STATUS.green }, { key: 'amber', label: 'Amber', value: count('amber'), color: STATUS.amber },
      { key: 'red', label: 'Red', value: count('red'), color: STATUS.red }, { key: 'grey', label: 'Grey', value: count('grey'), color: STATUS.grey }]} />
}

/** The server sends issued/passed/failed (plus missed/unavailable); older payloads send total/unmeasured. Accept both. */
export function challengeCounts(s: SessionReport['challenge_summary']) {
  const x = s as unknown as Record<string, number | undefined>
  const passed = x.passed ?? 0, failed = x.failed ?? 0
  const total = x.total ?? x.issued ?? passed + failed + (x.unmeasured ?? 0)
  return { total, passed, failed, unmeasured: x.unmeasured ?? Math.max(0, total - passed - failed) }
}

export function ChallengesDonut({ s }: { s: SessionReport['challenge_summary'] }) {
  const c = challengeCounts(s)
  return <Donut center={`${c.passed}/${c.total}`} sub="passed"
    data={[{ key: 'p', label: 'Passed', value: c.passed, color: STATUS.green }, { key: 'f', label: 'Failed', value: c.failed, color: STATUS.red }, { key: 'u', label: 'Not measured', value: c.unmeasured, color: STATUS.grey }]} />
}

/** Stacked bar of the reasons behind the colour, by severity. */
export function ReasonsBar({ reasons }: { reasons: Reason[] }) {
  const [active, setActive] = useState<string | null>(null)
  const groups = [
    { key: 'indicator', label: 'Raised concerns', color: STATUS.red },
    { key: 'missing', label: 'Evidence gaps', color: STATUS.amber },
    { key: 'note', label: 'Notes', color: STATUS.grey },
    { key: 'ok', label: 'Looked fine', color: STATUS.green },
  ].map((g) => ({ ...g, value: reasons.filter((r) => r.severity === g.key).length }))
  const total = reasons.length || 1
  return (
    <div className="space-y-4">
      <div className="flex h-3.5 w-full overflow-hidden rounded-full bg-white/[0.06]" role="img" aria-label={groups.map((g) => `${g.label}: ${g.value}`).join(', ')}>
        {groups.filter((g) => g.value).map((g) => (
          <span key={g.key} onMouseEnter={() => setActive(g.key)} onMouseLeave={() => setActive(null)} title={`${g.label}: ${g.value}`}
            className="h-full origin-left animate-[growX_.9s_cubic-bezier(.3,.7,.2,1)_both] transition-opacity duration-200 first:rounded-l-full last:rounded-r-full"
            style={{ width: `${(g.value / total) * 100}%`, background: g.color, opacity: active && active !== g.key ? 0.35 : 1 }} />))}
      </div>
      <Legend items={groups} active={active} onHover={setActive} />
    </div>
  )
}

/** Semicircle gauge: median face similarity against the match threshold (and the lowest sample). */
export function SimilarityGauge({ median, min, threshold }: { median: number | null; min: number | null; threshold: number | null }) {
  const R = 70, cx = 90, cy = 86
  const pt = (v: number) => { const a = Math.PI * (1 - Math.max(0, Math.min(1, v))); return [cx + R * Math.cos(a), cy - R * Math.sin(a)] as const }
  const arc = (v: number) => { const [x, y] = pt(v); return `M ${cx - R} ${cy} A ${R} ${R} 0 0 1 ${x.toFixed(2)} ${y.toFixed(2)}` }
  const ok = median !== null && threshold !== null && median >= threshold
  const color = median === null ? STATUS.grey : ok ? STATUS.green : STATUS.amber
  return (
    <div className="flex flex-col items-center">
      <svg viewBox="0 0 180 100" className="w-full max-w-[220px]" role="img" aria-label={`Median similarity ${fmt(median)}, threshold ${fmt(threshold)}`}>
        <path d={arc(1)} fill="none" stroke="rgba(255,255,255,0.08)" strokeWidth="12" strokeLinecap="round" />
        {median !== null && <path d={arc(median)} fill="none" stroke={color} strokeWidth="12" strokeLinecap="round" pathLength={100} strokeDasharray="100" className="animate-drawArc" />}
        {threshold !== null && (() => { const [x, y] = pt(threshold); const [x2, y2] = [cx + (x - cx) * 1.2, cy + (y - cy) * 1.2]; return <g><line x1={x} y1={y} x2={x2} y2={y2} stroke={STATUS.ivory} strokeWidth="2" /><text x={x2} y={y2 - 4} textAnchor="middle" fontSize="8" fill="#A7ADAC">threshold</text></g> })()}
        {min !== null && (() => { const [x, y] = pt(min); return <circle cx={x} cy={y} r="4" fill="#111617" stroke={STATUS.coral} strokeWidth="2"><title>Lowest sample {fmt(min)}</title></circle> })()}
        <text x={cx} y={cy - 8} textAnchor="middle" fontFamily="Manrope, Inter, sans-serif" fontWeight={800} fontSize="24" fill="#fff">{fmt(median)}</text>
        <text x={cx} y={cy + 8} textAnchor="middle" fontSize="8" letterSpacing="1.5" fill="#7F8786">MEDIAN SIMILARITY</text>
      </svg>
      <p className="mt-1 text-xs text-slate-500">needs {fmt(threshold)} · lowest <span className="text-brand-300">{fmt(min)}</span></p>
    </div>
  )
}

/** One row per detector: median score bar, highest-score marker and threshold line, each on the detector's own scale. Hover for numbers. */
export function DetectorBullets({ detectors }: { detectors: SessionReport['detectors'] }) {
  const [hover, setHover] = useState<string | null>(null)
  return (
    <ul className="space-y-4">
      {detectors.map((d) => {
        const max = Math.max(1, d.highest_score ?? 0, d.threshold ?? 0)
        const pc = (v: number | null) => (v === null ? 0 : (v / max) * 100)
        const color = d.flagged ? STATUS.red : d.median_score === null ? STATUS.grey : STATUS.coral
        const on = hover === d.detector
        return (
          <li key={d.detector} tabIndex={0} onMouseEnter={() => setHover(d.detector)} onMouseLeave={() => setHover(null)} onFocus={() => setHover(d.detector)} onBlur={() => setHover(null)}
            className={`rounded-xl px-3 py-2.5 outline-none transition-colors ${on ? 'bg-white/[0.05]' : ''}`}>
            <div className="mb-2 flex flex-wrap items-center justify-between gap-2 text-sm">
              <span className="text-slate-200">{d.label}</span>
              <span className="flex items-center gap-2 text-xs">
                {d.flagged && <span className="rounded-full border border-red-400/40 bg-red-500/10 px-2 py-0.5 font-semibold text-red-300">flagged</span>}
                <span className="text-slate-500">{d.status}</span>
              </span>
            </div>
            <div className="relative h-3 rounded-full bg-white/[0.06]">
              <span className="absolute inset-y-0 left-0 origin-left animate-[growX_.9s_cubic-bezier(.3,.7,.2,1)_both] rounded-full" style={{ width: `${pc(d.median_score)}%`, background: color }} />
              {d.highest_score !== null && <span className="absolute top-1/2 h-4 w-4 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 bg-ink-900" style={{ left: `${pc(d.highest_score)}%`, borderColor: color }} />}
              {d.threshold !== null && <span className="absolute -top-1.5 h-6 w-[2px] -translate-x-1/2 rounded bg-slate-100" style={{ left: `${pc(d.threshold)}%` }} />}
            </div>
            <div className={`grid overflow-hidden text-xs text-slate-400 transition-all duration-300 ${on ? 'mt-2 grid-rows-[1fr] opacity-100' : 'grid-rows-[0fr] opacity-0'}`}>
              <p className="min-h-0">median <b className="text-white">{fmt(d.median_score)}</b> · highest <b className="text-white">{fmt(d.highest_score)}</b> · threshold <b className="text-white">{fmt(d.threshold)}</b> · {d.samples} samples ({d.usable_samples} usable){d.error_code ? ` · ${d.error_code}` : ''}</p>
            </div>
          </li>)
      })}
      <li className="flex flex-wrap gap-4 px-3 text-[11px] text-slate-500">
        <span className="flex items-center gap-1.5"><span className="h-2 w-5 rounded-full bg-brand-400" />median score</span>
        <span className="flex items-center gap-1.5"><span className="h-3 w-3 rounded-full border-2 border-brand-400" />highest score</span>
        <span className="flex items-center gap-1.5"><span className="h-3 w-[2px] bg-slate-100" />threshold</span>
      </li>
    </ul>
  )
}

/** Challenges over the session: when each was issued (x) and how long the customer took (y), coloured by result. */
export function ChallengeTimeline({ items, medianMs }: { items: NonNullable<SessionReport['session_analysis']>['challenges_over_time']; medianMs: number | null }) {
  const pts = items.filter((c) => c.response_ms !== null).map((c) => ({ x: c.at_s, y: +(c.response_ms! / 1000).toFixed(2), type: c.type.replace(/_/g, ' '), result: c.result ?? c.status, seq: c.seq }))
  const groups = [
    { key: 'passed', color: STATUS.green, data: pts.filter((p) => p.result === 'passed') },
    { key: 'failed', color: STATUS.red, data: pts.filter((p) => p.result === 'failed') },
    { key: 'other', color: STATUS.amber, data: pts.filter((p) => p.result !== 'passed' && p.result !== 'failed') },
  ]
  const unmeasured = items.length - pts.length
  if (!pts.length) return <p className="text-sm text-slate-500">No reaction times were measured for these challenges.</p>
  return (
    <div>
      <div className="h-56">
        <ResponsiveContainer width="100%" height="100%">
          <ScatterChart margin={{ top: 10, right: 16, bottom: 18, left: 0 }}>
            <XAxis type="number" dataKey="x" name="At" unit=" s" stroke="#7F8786" fontSize={11} tickLine={false} axisLine={{ stroke: 'rgba(255,255,255,0.1)' }} label={{ value: 'seconds into the session', position: 'insideBottom', offset: -10, fill: '#7F8786', fontSize: 11 }} />
            <YAxis type="number" dataKey="y" name="Reaction" unit=" s" stroke="#7F8786" fontSize={11} tickLine={false} axisLine={false} width={44} />
            <ZAxis range={[90, 90]} />
            {medianMs !== null && <ReferenceLine y={+(medianMs / 1000).toFixed(2)} stroke={STATUS.coral} strokeDasharray="4 4" label={{ value: 'median', position: 'insideTopRight', fill: STATUS.coral, fontSize: 10 }} />}
            <Tooltip cursor={{ stroke: 'rgba(255,255,255,0.15)' }} contentStyle={tooltipStyle}
              content={({ payload }) => { const p = payload?.[0]?.payload as (typeof pts)[number] | undefined; return p ? <div style={tooltipStyle}><b>#{p.seq} {p.type}</b><br />{p.result} · reacted in {p.y} s · at {p.x} s</div> : null }} />
            {groups.map((g) => g.data.length ? <Scatter key={g.key} data={g.data} fill={g.color} stroke="#111617" strokeWidth={2} /> : null)}
          </ScatterChart>
        </ResponsiveContainer>
      </div>
      <div className="mt-1 flex flex-wrap gap-4 text-[11px] text-slate-500">
        {groups.map((g) => <span key={g.key} className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-full" style={{ background: g.color }} />{g.key === 'other' ? 'other result' : g.key}</span>)}
        {unmeasured > 0 && <span>{unmeasured} without a measured reaction time (not plotted)</span>}
      </div>
    </div>
  )
}

/** Every evidence family as a coloured segment; hover or focus one to read what it found. */
export function FamilyStrip({ families }: { families: Family[] }) {
  const [sel, setSel] = useState<string>(families[0]?.id ?? '')
  const f = families.find((x) => x.id === sel) ?? families[0]
  if (!f) return null
  return (
    <div className="space-y-4">
      <div className="grid gap-1.5" style={{ gridTemplateColumns: `repeat(${families.length}, minmax(0, 1fr))` }}>
        {families.map((x) => (
          <button key={x.id} type="button" onMouseEnter={() => setSel(x.id)} onFocus={() => setSel(x.id)} onClick={() => setSel(x.id)} aria-pressed={sel === x.id}
            className={`group flex flex-col gap-2 rounded-xl p-1.5 text-left transition-colors ${sel === x.id ? 'bg-white/[0.06]' : 'hover:bg-white/[0.03]'}`}>
            <span className={`h-2.5 rounded-full transition-transform duration-300 ${sel === x.id ? 'scale-y-[1.6]' : ''}`} style={{ background: FAM_COLOR[x.status] }} />
            <span className="hidden truncate text-[11px] text-slate-400 sm:block">{x.label}</span>
          </button>))}
      </div>
      <div key={f.id} className="animate-fadeIn rounded-2xl border border-white/[0.07] bg-white/[0.02] p-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span className="font-display font-semibold text-white">{f.label}</span>
          <span className="rounded-full px-2.5 py-0.5 text-xs font-semibold text-ink-950" style={{ background: FAM_COLOR[f.status] }}>{f.status.toUpperCase()}</span>
        </div>
        <p className="mt-1 text-xs text-slate-500">{f.samples} sample{f.samples === 1 ? '' : 's'}{f.score !== null && f.score !== undefined ? ` · score ${f.score.toFixed(2)}` : ''}{f.threshold !== null && f.threshold !== undefined ? ` · threshold ${f.threshold.toFixed(2)}` : ''}{f.positive ? ' · positively confirmed' : ''}</p>
        {f.explain && <p className="mt-2 text-sm text-slate-300">{f.explain}</p>}
      </div>
    </div>
  )
}

/** Face similarity to the start photo across the session, with the match threshold. */
export function FaceSimilarityChart({ points, threshold }: { points: { t: number; similarity: number }[]; threshold: number | null }) {
  return (
    <div className="h-48">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={points} margin={{ top: 8, right: 12, bottom: 4, left: 0 }}>
          <defs><linearGradient id="simFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor={STATUS.coral} stopOpacity={0.45} /><stop offset="100%" stopColor={STATUS.coral} stopOpacity={0} /></linearGradient></defs>
          <CartesianGrid stroke="rgba(255,255,255,0.05)" vertical={false} />
          <XAxis dataKey="t" type="number" domain={['dataMin', 'dataMax']} unit="s" stroke="#7F8786" fontSize={11} tickLine={false} axisLine={false} />
          <YAxis domain={[0, 1]} stroke="#7F8786" fontSize={11} tickLine={false} axisLine={false} width={32} />
          {threshold !== null && <ReferenceLine y={threshold} stroke={STATUS.ivory} strokeDasharray="4 4" label={{ value: 'threshold', position: 'insideTopRight', fill: '#A7ADAC', fontSize: 10 }} />}
          <Tooltip contentStyle={tooltipStyle} labelFormatter={(t) => `${t} s into the session`} formatter={(v: number) => [v.toFixed(3), 'similarity']} />
          <Area type="monotone" dataKey="similarity" stroke={STATUS.coral} strokeWidth={2} fill="url(#simFill)" activeDot={{ r: 5, fill: STATUS.coral, stroke: '#111617', strokeWidth: 2 }} />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  )
}
