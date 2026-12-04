import { useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { AlertOctagon, Ban, CheckCircle2, CircleHelp, FileAudio, FileImage, FileVideo, Gauge, ScanSearch, Send, ShieldCheck, UploadCloud } from 'lucide-react'
import { spotcheck, pct, type Check, type Decision, type SpotResult } from '../features/spotcheck'
import { SafeguardsPanel } from '../components/SafeguardsPanel'
import { Card, ErrorBox, Pill, SectionTitle, Spinner, btnDanger, btnGhost, btnPrimary, btnSuccess, inputCls, PageHeader } from '../components/ui'

type Row = { id: number; file: File; status: 'queued' | 'running' | 'done' | 'error'; result?: SpotResult; error?: string; decided?: string }
const VERDICT = {
  LIKELY_FAKE: { tone: 'red', title: 'ALERT: likely manipulated', box: 'border-red-400/50 bg-red-500/10', Icon: AlertOctagon, icon: 'text-red-300' },
  NO_SIGN_OF_MANIPULATION: { tone: 'green', title: 'No sign of manipulation', box: 'border-emerald-400/40 bg-emerald-500/[0.07]', Icon: CheckCircle2, icon: 'text-emerald-300' },
  INCONCLUSIVE: { tone: 'slate', title: 'Inconclusive', box: 'border-white/15 bg-white/[0.03]', Icon: CircleHelp, icon: 'text-slate-300' },
} as const
const STATE_TONE = { flagged: 'red', clear: 'green', inconclusive: 'amber', unavailable: 'slate', not_applicable: 'slate' } as const
const KIND_ICON = { image: FileImage, video: FileVideo, audio: FileAudio }
const ACCEPT = 'image/jpeg,image/png,video/mp4,video/quicktime,video/webm,video/x-matroska,video/x-msvideo,audio/wav,audio/x-wav,audio/flac,audio/ogg,audio/mpeg,audio/mp4,.m4a,.mkv,.avi'

function CheckRow({ c, rel }: { c: Check; rel?: SpotResult['reliability'][string] }) {
  return (
    <li className="rounded-lg border border-white/[0.06] p-3 text-sm">
      <div className="flex flex-wrap items-center justify-between gap-2"><span className="font-medium text-slate-200">{c.label}</span><Pill tone={STATE_TONE[c.state]}>{c.state.replace('_', ' ')}</Pill></div>
      <p className="mt-1 text-slate-400">{c.why}</p>
      {c.frames_scored != null && c.frames_scored > 1 && <p className="mt-1 text-xs text-slate-500">{c.frames_scored} frames scored{c.flagged_fraction != null ? `, ${pct(c.flagged_fraction)} above the threshold` : ''}.</p>}
      {rel && <p className="mt-1 flex items-center gap-1.5 text-xs text-slate-500"><Gauge className="h-3.5 w-3.5" />Measured on {rel.items} unseen samples: caught {pct(rel.tpr)} of fakes, wrongly flagged {pct(rel.fpr)} of genuine ones. <Link to="/accuracy" className="text-brand-300 hover:underline">Details</Link></p>}
    </li>
  )
}

function ResultCard({ row, onDecided }: { row: Row; onDecided: (id: number, text: string) => void }) {
  const r = row.result as SpotResult
  const v = VERDICT[r.verdict]
  const [note, setNote] = useState('')
  const [busy, setBusy] = useState<Decision | null>(null)
  const [err, setErr] = useState<string | null>(null)
  const KindIcon = KIND_ICON[r.media.kind]
  const decide = async (d: Decision) => {
    setBusy(d); setErr(null)
    try { const x = await spotcheck.decide(r.sha256, d, note); onDecided(row.id, `${x.meaning} (recorded by ${x.by})`) }
    catch (e) { setErr(e instanceof Error ? e.message : 'Could not record the decision.') } finally { setBusy(null) }
  }
  return (
    <Card className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 text-sm text-slate-400">
        <span className="inline-flex items-center gap-2 break-all"><KindIcon className="h-4 w-4 shrink-0" />{r.file_name}</span>
        <span>{r.media.kind}{r.media.duration_s ? ` · ${r.media.duration_s}s` : ''}{r.media.width ? ` · ${r.media.width}x${r.media.height}` : ''}{r.media.kind === 'video' ? (r.media.has_audio ? ' · with sound' : ' · no sound') : ''} · {r.elapsed_s}s</span>
      </div>
      <div role={r.verdict === 'LIKELY_FAKE' ? 'alert' : 'status'} className={`rounded-xl border p-4 ${v.box}`}>
        <div className="flex items-start gap-3"><v.Icon className={`mt-0.5 h-6 w-6 shrink-0 ${v.icon}`} />
          <div><p className="text-lg font-semibold text-white">{v.title}</p><p className="text-sm text-slate-300">{r.verdict_text}</p>
            <p className="mt-2 text-xs uppercase tracking-wider text-slate-500">Why</p>
            <ul className="mt-1 list-disc space-y-0.5 pl-5 text-sm text-slate-200">{r.reasons.map((x) => <li key={x}>{x}</li>)}</ul></div></div>
      </div>
      <ul className="space-y-2">{r.checks.map((c) => <CheckRow key={c.id} c={c} rel={r.reliability[c.id]} />)}</ul>
      <div className="space-y-2 border-t border-white/[0.06] pt-3">
        <p className="text-sm font-medium text-slate-200">Your decision <span className="font-normal text-slate-500">(a person decides; the system only alerts)</span></p>
        {row.decided ? <p className="flex items-center gap-2 text-sm text-emerald-300"><CheckCircle2 className="h-4 w-4" />{row.decided}</p> : (<>
          <input className={inputCls} maxLength={300} value={note} onChange={(e) => setNote(e.target.value)} placeholder="Note for the record (optional)" aria-label="Decision note" />
          <div className="flex flex-wrap gap-2">
            <button className={btnDanger} disabled={busy !== null} onClick={() => void decide('confirmed_fraud')}>{busy === 'confirmed_fraud' ? <Spinner /> : <Ban className="h-4 w-4" />}Confirm fraud: block and report</button>
            <button className={btnGhost} disabled={busy !== null} onClick={() => void decide('escalated')}>{busy === 'escalated' ? <Spinner /> : <Send className="h-4 w-4" />}Escalate to fraud team</button>
            <button className={btnSuccess} disabled={busy !== null} onClick={() => void decide('genuine')}>{busy === 'genuine' ? <Spinner /> : <ShieldCheck className="h-4 w-4" />}Genuine: false alarm</button>
          </div></>)}
        {err && <ErrorBox message={err} />}
      </div>
      <p className="text-xs text-slate-500">{r.privacy} SHA-256 <span className="font-mono">{r.sha256.slice(0, 16)}…</span></p>
    </Card>
  )
}

/** Officer / judge: any image, video or audio file through every applicable detector, with a fused verdict, its reasons, how reliable
 *  each check measured on unseen data, and the person's decision (recorded in the audit log). */
export default function SpotCheckPage() {
  const [rows, setRows] = useState<Row[]>([])
  const [drag, setDrag] = useState(false)
  const nextId = useRef(1)
  const running = useRef(false)
  const queue = useRef<Row[]>([])
  const pump = async () => {
    if (running.current) return
    running.current = true
    while (queue.current.length) {
      const row = queue.current.shift() as Row
      setRows((p) => p.map((x) => (x.id === row.id ? { ...x, status: 'running' } : x)))
      try { const result = await spotcheck.run(row.file); setRows((p) => p.map((x) => (x.id === row.id ? { ...x, status: 'done', result } : x))) }
      catch (e) { setRows((p) => p.map((x) => (x.id === row.id ? { ...x, status: 'error', error: e instanceof Error ? e.message : 'Analysis failed.' } : x))) }
    }
    running.current = false
  }
  const add = (files: FileList | null) => {
    if (!files?.length) return
    const added = Array.from(files).map((file) => ({ id: nextId.current++, file, status: 'queued' as const }))
    queue.current.push(...added)
    setRows((p) => [...added, ...p])
    void pump()
  }
  const done = rows.filter((r) => r.result)
  const counts = { fake: done.filter((r) => r.result?.verdict === 'LIKELY_FAKE').length, clear: done.filter((r) => r.result?.verdict === 'NO_SIGN_OF_MANIPULATION').length, unsure: done.filter((r) => r.result?.verdict === 'INCONCLUSIVE').length }
  return (
    <div className="space-y-6">
      <PageHeader eyebrow={<><ScanSearch className="h-3.5 w-3.5" />Officer · Media check</>} title={<><span className="font-light">Spot </span><span className="font-extrabold">check</span></>}
        lead="Check any photo, video or voice recording: the face, the voice and lip sync are each tested, and you decide what happens next."
        actions={<Link to="/accuracy" className={btnGhost}><Gauge className="h-4 w-4" />Measured accuracy</Link>} />
      <label onDragOver={(e) => { e.preventDefault(); setDrag(true) }} onDragLeave={() => setDrag(false)} onDrop={(e) => { e.preventDefault(); setDrag(false); add(e.dataTransfer.files) }}
        className={`group relative flex cursor-pointer flex-col items-center gap-3 overflow-hidden rounded-[24px] border-2 border-dashed px-6 py-14 text-center transition-all duration-300 sm:py-16 ${drag ? 'border-brand-400 bg-brand-400/10' : 'border-white/15 bg-ink-800/40 hover:border-brand-400/50 hover:bg-ink-800/70'}`}>
        <span aria-hidden className="pointer-events-none absolute left-1/2 top-1/2 h-[420px] w-[420px] -translate-x-1/2 -translate-y-1/2 rounded-full border border-white/[0.04]" />
        <span aria-hidden className="pointer-events-none absolute left-1/2 top-1/2 h-[260px] w-[260px] -translate-x-1/2 -translate-y-1/2 rounded-full border border-white/[0.05]" />
        <span className={`relative grid h-16 w-16 place-items-center rounded-full border transition-all duration-300 ${drag ? 'scale-110 border-brand-400 bg-brand-400 text-ink-950' : 'border-brand-400/40 bg-brand-400/10 text-brand-300 group-hover:scale-105'}`}><UploadCloud className="h-7 w-7" /></span>
        <span className="relative font-display text-xl font-semibold text-white sm:text-2xl">Drop files here, or click to choose</span>
        <span className="relative max-w-xl text-sm text-slate-400">Images (JPEG, PNG) · videos (MP4, MOV, WebM, MKV, AVI, with sound) · audio (WAV, FLAC, OGG, MP3, M4A). Several at once is fine.</span>
        <input type="file" multiple accept={ACCEPT} className="sr-only" onChange={(e) => { add(e.target.files); e.target.value = '' }} />
      </label>
      {done.length > 1 && <div className="flex flex-wrap gap-2 text-sm"><Pill tone="red">{counts.fake} likely fake</Pill><Pill tone="green">{counts.clear} no sign</Pill><Pill tone="slate">{counts.unsure} inconclusive</Pill><span className="text-slate-500">of {done.length} checked</span></div>}
      <div className="space-y-4">
        {rows.map((r) => r.result ? <ResultCard key={r.id} row={r} onDecided={(id, text) => setRows((p) => p.map((x) => (x.id === id ? { ...x, decided: text } : x)))} />
          : <Card key={r.id} className="flex items-center justify-between gap-3 !py-4 text-sm"><span className="break-all text-slate-300">{r.file.name}</span>
            {r.status === 'error' ? <span className="text-red-300">{r.error}</span> : <span className="inline-flex items-center gap-2 text-slate-400">{r.status === 'running' ? <><Spinner />Analysing… (a video takes 10–30 s on CPU)</> : 'Waiting'}</span>}</Card>)}
      </div>
      {rows.length === 0 && <Card><SectionTitle>What happens to a file</SectionTitle>
        <ol className="list-decimal space-y-1 pl-5 text-sm text-slate-400">
          <li>It is decoded in memory: never saved to disk, and discarded after the analysis.</li>
          <li>Photo: the face deepfake model. Voice recording: the voice-clone model. Video: both, plus lip sync on the part with the most speech.</li>
          <li>One flagged check raises an alert with its reason; if nothing could be judged the answer is "inconclusive", never "genuine".</li>
          <li>You decide: confirm fraud, escalate, or mark a false alarm. Your decision and the file's fingerprint (not the file) go to the audit log.</li>
        </ol></Card>}
      <SafeguardsPanel />
    </div>
  )
}
