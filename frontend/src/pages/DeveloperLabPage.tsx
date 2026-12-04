import { useCallback, useEffect, useState } from 'react'
import { FlaskConical, RefreshCw, ShieldCheck } from 'lucide-react'
import { devlab } from '../features/devlab/devlabService'
import { useAsync } from '../hooks/useAsync'
import { ModelHealth } from '../components/devlab/ModelHealth'
import { NewTestPanel } from '../components/devlab/NewTestPanel'
import { JobView } from '../components/devlab/JobView'
import { Card, Empty, ErrorBox, Loading, Pill, SectionTitle, Spinner, btnGhost, PageHeader } from '../components/ui'
import { fmtTime } from '../utils/format'
import type { DevModelsStatus } from '../types/devlab'

const JOB_TONE = { draft: 'slate', queued: 'amber', running: 'cyan', completed: 'green', cancelled: 'slate', failed: 'red' } as const

/** Developer-only model test lab (/developer): evaluates the real deepfake detectors on offline test files and datasets, completely
 *  separate from customer sessions, officer dashboards, evidence and WebSockets. The backend enforces the developer role on every call. */
export default function DeveloperLabPage() {
  const models = useAsync(() => devlab.models(), [])
  const jobs = useAsync(() => devlab.jobs(), [])
  const [status, setStatus] = useState<DevModelsStatus | null>(null)
  const [selected, setSelected] = useState<string | null>(null)
  useEffect(() => { if (models.data) setStatus(models.data) }, [models.data])
  useEffect(() => { if (!selected && jobs.data?.items[0]) setSelected(jobs.data.items[0].id) }, [jobs.data, selected])
  const anyActive = Boolean(jobs.data?.items.some((j) => j.status === 'queued' || j.status === 'running'))
  const { reload: reloadJobs } = jobs
  useEffect(() => { if (!anyActive) return; const t = window.setInterval(reloadJobs, 5000); return () => window.clearInterval(t) }, [anyActive, reloadJobs])
  const onStarted = useCallback((id: string) => { setSelected(id); reloadJobs() }, [reloadJobs])
  const onDeleted = useCallback(() => { setSelected(null); reloadJobs() }, [reloadJobs])

  return (
    <div className="space-y-6">
      <PageHeader eyebrow={<><FlaskConical className="h-3.5 w-3.5" />Developer</>} title={<><span className="font-light">AI model </span><span className="font-extrabold">test lab</span></>}
        lead="Test the deepfake detectors on offline images, videos and audio. Nothing here touches customer sessions or officer reviews."
        actions={<Pill tone="cyan"><ShieldCheck className="h-3 w-3" />Developer only</Pill>} />
      {models.error && !status ? <ErrorBox message={models.error} onRetry={models.reload} /> : !status ? <Loading /> : (<>
        <ModelHealth status={status} onChange={setStatus} />
        <NewTestPanel models={status} onStarted={onStarted} />
      </>)}
      <div className="grid gap-6 xl:grid-cols-[18rem,1fr]">
        <Card className="h-fit !p-4">
          <SectionTitle right={<button className={btnGhost} aria-label="Refresh test jobs" onClick={reloadJobs} disabled={jobs.refreshing}>{jobs.refreshing ? <Spinner /> : <RefreshCw className="h-4 w-4" />}</button>}>Test jobs</SectionTitle>
          {jobs.error && !jobs.data && <ErrorBox message={jobs.error} onRetry={reloadJobs} />}
          {jobs.data && jobs.data.items.length === 0 && <Empty title="No tests yet" hint="Upload a file or pick a dataset above." />}
          <ul className="space-y-1">{jobs.data?.items.map((j) => (
            <li key={j.id}><button onClick={() => setSelected(j.id)} aria-current={selected === j.id} className={`relative w-full rounded-xl border px-3 py-2.5 text-left text-sm transition-all duration-200 ${selected === j.id ? 'border-brand-400/50 bg-brand-400/10 before:absolute before:left-0 before:top-1/2 before:h-5 before:w-[3px] before:-translate-y-1/2 before:rounded-r-full before:bg-brand-400' : 'border-transparent hover:border-white/10 hover:bg-white/[0.04]'}`}>
              <span className="flex items-center justify-between gap-2"><span className="truncate text-slate-200">{j.name}</span><Pill tone={JOB_TONE[j.status]}>{j.status}</Pill></span>
              <span className="text-xs text-slate-500">{j.finished_items}/{j.total_items} · {fmtTime(j.created_at)}</span></button></li>))}</ul>
        </Card>
        <div>{selected ? <JobView key={selected} jobId={selected} onDeleted={onDeleted} onChanged={reloadJobs} /> : <Card><Empty title="Select a test job" hint="Its progress, metrics and results appear here." /></Card>}</div>
      </div>
    </div>
  )
}
