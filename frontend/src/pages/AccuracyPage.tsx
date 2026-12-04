import { Link } from 'react-router-dom'
import { AlertTriangle, Gauge, ScanSearch } from 'lucide-react'
import { spotcheck, pct, type SetMetrics } from '../features/spotcheck'
import { useAsync } from '../hooks/useAsync'
import { Card, ErrorBox, Loading, Pill, SectionTitle, btnGhost, PageHeader } from '../components/ui'
import { fmtTime } from '../utils/format'

const auc = (x: number | null | undefined) => (x == null ? '–' : x.toFixed(3))

function SetTable({ sets, threshold }: { sets: Record<string, SetMetrics>; threshold: number }) {
  const rows = Object.entries(sets)
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[46rem] text-sm">
        <thead><tr className="text-left">
          <th className="p-2">Test set (never used for training)</th><th className="p-2 text-right">Real / fake</th><th className="p-2 text-right">AUC</th>
          <th className="p-2 text-right" title="Fakes caught">Fakes caught</th><th className="p-2 text-right" title="Genuine items wrongly flagged">False alarms</th>
          <th className="p-2 text-right">Accuracy</th><th className="p-2 text-right">Inconclusive</th></tr></thead>
        <tbody>{rows.map(([k, m]) => (
          <tr key={k} className="border-t border-white/[0.06]">
            <td className="p-2 text-slate-200">{m.title}</td><td className="p-2 text-right tabular-nums text-slate-400">{m.n_real} / {m.n_fake}</td>
            <td className="p-2 text-right tabular-nums">{auc(m.auc)}</td><td className="p-2 text-right tabular-nums">{pct(m.tpr)}</td>
            <td className={`p-2 text-right tabular-nums ${(m.fpr ?? 0) > 0.1 ? 'text-amber-300' : ''}`}>{pct(m.fpr)}</td>
            <td className="p-2 text-right tabular-nums">{pct(m.accuracy)}</td><td className="p-2 text-right tabular-nums text-slate-400">{pct(m.inconclusive)}</td>
          </tr>))}</tbody>
      </table>
      <p className="mt-2 text-xs text-slate-500">At the live threshold {threshold}. AUC is threshold-free (0.5 = chance, 1 = perfect). "Inconclusive" = no usable face or speech, never counted as a pass.</p>
    </div>
  )
}

function Failures({ sets }: { sets: Record<string, SetMetrics> }) {
  const items = Object.entries(sets).filter(([, m]) => m.worst_misses.length || m.worst_false_alarms.length)
  if (!items.length) return null
  return (
    <details className="text-sm"><summary className="cursor-pointer text-slate-300">Named failure cases (worst misses and false alarms per set)</summary>
      <div className="mt-2 grid gap-3 md:grid-cols-2">{items.map(([k, m]) => (
        <div key={k} className="rounded-lg border border-white/[0.06] p-3"><p className="text-xs uppercase tracking-wider text-slate-500">{m.title}</p>
          {m.worst_misses.length > 0 && <p className="mt-1 text-slate-400"><span className="text-amber-300">Missed fakes:</span> {m.worst_misses.map((x) => `${x.file.split('/').pop()} (${x.score})`).join(', ')}</p>}
          {m.worst_false_alarms.length > 0 && <p className="mt-1 text-slate-400"><span className="text-red-300">False alarms:</span> {m.worst_false_alarms.map((x) => `${x.file.split('/').pop()} (${x.score})`).join(', ')}</p>}
        </div>))}</div></details>
  )
}

/** Measured accuracy of every detector on independent data, with false positives and failure cases (docs/eval/results.json). */
export default function AccuracyPage() {
  const a = useAsync(() => spotcheck.accuracy(), [])
  const d = a.data?.detectors
  return (
    <div className="space-y-6">
      <PageHeader eyebrow={<><Gauge className="h-3.5 w-3.5" />Officer · Evaluation</>} title={<><span className="font-light">Measured </span><span className="font-extrabold">accuracy</span></>}
        lead="Every number below was measured through the live code on public data none of the models was trained on."
        actions={<Link to="/spot-check" className={btnGhost}><ScanSearch className="h-4 w-4" />Try your own file</Link>} />
      {a.loading && <Loading />}
      {a.error && !a.data && <ErrorBox message={a.error} onRetry={a.reload} />}
      {a.data && d && (<>
        <p className="text-xs text-slate-500">Measured {fmtTime(a.data.generated_at)} on code {a.data.code_commit || 'unknown'} ({a.data.machine}). Reproduce: <code className="text-slate-300">python scripts/build_eval_kit.py && python scripts/run_evaluation.py</code></p>
        {d.face_deepfake && <Card className="space-y-3"><SectionTitle hint={d.face_deepfake.model}>Face deepfake (photos and video frames)</SectionTitle>
          {d.face_deepfake.trained_on && <p className="text-xs text-slate-500">Trained on: {d.face_deepfake.trained_on}.</p>}
          <SetTable sets={d.face_deepfake.sets} threshold={d.face_deepfake.threshold} />
          {d.face_deepfake.held_out_dataset && <div className="rounded-lg border border-white/[0.06] p-3 text-sm">
            <p className="font-medium text-slate-200">Harder test: a whole dataset held out</p>
            <p className="text-xs text-slate-500">For each row, a classifier trained WITHOUT that source at all (another generator, other people, other cameras). This is the honest estimate for a kit we have never seen.</p>
            <ul className="mt-2 space-y-1">{Object.entries(d.face_deepfake.held_out_dataset).map(([k, m]) => <li key={k} className="flex flex-wrap justify-between gap-2"><span className="text-slate-300">{d.face_deepfake?.sets[k]?.title ?? k}</span><span className="tabular-nums text-slate-400">AUC {auc(m.auc)} · fakes caught {pct(m.tpr)} · false alarms {pct(m.fpr)}</span></li>)}</ul></div>}
          <Failures sets={d.face_deepfake.sets} /></Card>}
        {d.voice && <Card className="space-y-3"><SectionTitle hint={d.voice.model}>Voice clone / synthetic speech</SectionTitle>
          {d.voice.trained_on && <p className="text-xs text-slate-500">Trained on: {d.voice.trained_on}.</p>}
          <SetTable sets={d.voice.sets} threshold={d.voice.threshold} /><Failures sets={d.voice.sets} /></Card>}
        <div className="grid gap-4 lg:grid-cols-2">
          {d.face_match && <Card className="space-y-2"><SectionTitle hint={d.face_match.title}>Face match (same person as the start photo)</SectionTitle>
            <div className="flex flex-wrap gap-2"><Pill tone="green">genuine accepted {pct(d.face_match.genuine_accepted)}</Pill><Pill tone={d.face_match.impostors_accepted > 0.01 ? 'amber' : 'green'}>impostors accepted {pct(d.face_match.impostors_accepted, 2)}</Pill><Pill tone="slate">AUC {auc(d.face_match.auc)}</Pill></div>
            <p className="text-xs text-slate-500">{d.face_match.genuine_pairs} genuine and {d.face_match.impostor_pairs} impostor pairs; {d.face_match.start_photos_accepted} of {d.face_match.people} start photos enrolled. Cosine threshold {d.face_match.threshold}.</p></Card>}
          {d.lipsync && <Card className="space-y-2"><SectionTitle hint={d.lipsync.title}>Lip sync (voice matches the lips)</SectionTitle>
            <ul className="space-y-1 text-sm">{Object.entries(d.lipsync.conditions).map(([k, c]) => <li key={k} className="flex flex-wrap justify-between gap-2"><span className="text-slate-300">{k.replace(/_/g, ' ')}</span><span className="text-slate-400">flagged {pct(c.flagged_rate)} · confidence {c.confidence_median ?? '–'} · {Object.entries(c.verdicts).map(([v, n]) => `${v.replace('_', ' ')} ${n}`).join(', ')}</span></li>)}</ul></Card>}
        </div>
        {d.iris && <Card className="space-y-2"><SectionTitle hint={d.iris.title}>Iris (close-up eye scan)</SectionTitle>
          <p className="text-sm text-slate-400">{d.iris.note}</p>
          <p className="text-xs text-slate-500">Verdicts: {Object.entries(d.iris.verdicts).map(([k, v]) => `${k}: ${Object.entries(v).map(([x, n]) => `${x} ${n}`).join(', ')}`).join(' · ')}</p></Card>}
        <Card className="space-y-2"><SectionTitle><span className="inline-flex items-center gap-2"><AlertTriangle className="h-4 w-4 text-amber-300" />Known limits</span></SectionTitle>
          <ul className="list-disc space-y-1 pl-5 text-sm text-slate-400">
            <li>Single-frame face models generalise poorly to generators they never saw; the table shows where. Live sessions therefore never rely on one model: liveness challenges, lip sync, face match and the camera/network checks are judged together.</li>
            <li>Scores are model outputs, not calibrated probabilities of fraud. A person makes every decision, and the alert always says which check fired and why.</li>
            <li>The test sets are public research data; your own customers' cameras, languages and attacks will differ. Re-run the measurement on your data before relying on a threshold.</li>
          </ul></Card>
      </>)}
    </div>
  )
}
