import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Activity, ArrowRight, ArrowUpRight, FileCheck2, Fingerprint, HeartPulse, ListChecks, Mic, Mouse, ScanFace, ShieldAlert, UserCheck, Video } from 'lucide-react'
import { btnGhost, btnPrimary } from '../components/ui'
import { VerificationDial } from '../components/VerificationDial'
import { useAuth } from '../features/auth/AuthContext'

const families = [
  { icon: Activity, t: 'Pipeline integrity', d: 'Is the camera real? Virtual-camera names and unnaturally regular frame timing are checked.' },
  { icon: ListChecks, t: 'Challenge-response', d: 'Random prompts, hidden from the customer until an officer releases them, defeat pre-recorded replays.' },
  { icon: Video, t: 'Audio-video consistency', d: 'Do the lips and the voice belong together? A synchronisation model scores it.' },
  { icon: Mic, t: 'Voice anti-spoofing', d: 'A speech model scores whether the voice may be synthetic or replayed.' },
  { icon: HeartPulse, t: 'Pulse (supporting)', d: 'A faint pulse in the face colour is measured. It supports a decision and never decides alone.' },
  { icon: Fingerprint, t: 'Provenance (supporting)', d: 'Document metadata is read for editing traces. Again supporting only.' },
]
const flow = [
  { icon: FileCheck2, t: 'Documents first', d: 'The customer uploads the documents needed to open an account. Formats, checksums and cross-document consistency are checked before any camera is switched on.' },
  { icon: ScanFace, t: 'Live check', d: 'Camera and microphone start only after the documents pass. Challenges are generated but held back.' },
  { icon: UserCheck, t: 'Officer in control', d: 'An officer approves each challenge, sees the evidence live, and can end the session at any moment.' },
]
const sections = [['top', 'Overview'], ['how', 'How it works'], ['families', 'Evidence'], ['limits', 'Limits']] as const

/** Highlights the section indicator (01–04) for whichever landing section is on screen. */
function useActiveSection() {
  const [active, setActive] = useState<string>('top')
  useEffect(() => {
    if (!('IntersectionObserver' in window)) return
    const io = new IntersectionObserver((entries) => {
      const v = entries.filter((e) => e.isIntersecting).sort((a, b) => b.intersectionRatio - a.intersectionRatio)[0]
      if (v) setActive(v.target.id)
    }, { threshold: [0.25, 0.5, 0.75] })
    sections.forEach(([id]) => { const el = document.getElementById(id); if (el) io.observe(el) })
    return () => io.disconnect()
  }, [])
  return active
}

export default function LandingPage() {
  const { user } = useAuth()
  const active = useActiveSection()
  return (
    <div className="space-y-24 sm:space-y-32">
      {/* ---------------------------------------------------------------- hero */}
      <section id="top" className="relative -mx-4 -mt-8 overflow-hidden sm:-mx-6 sm:-mt-10 lg:-mx-10 lg:-mt-[112px] lg:min-h-[772px]">
        {/* sand band between two charcoal arcs */}
        <div aria-hidden className="pointer-events-none absolute inset-0 hidden lg:block">
          <div className="absolute inset-y-0 left-[22%] w-[26%] bg-gradient-to-b from-sand-300 via-sand-400 to-sand-500" />
          <div className="shell-surface absolute right-[64%] top-1/2 aspect-square h-[150%] -translate-y-1/2 rounded-full shadow-[18px_0_36px_-18px_rgba(0,0,0,0.55)]" />
          <div className="shell-surface absolute left-[42%] top-1/2 aspect-square h-[150%] -translate-y-1/2 rounded-full shadow-[-18px_0_36px_-18px_rgba(0,0,0,0.55)]" />
        </div>

        {/* section indicator */}
        <nav aria-label="Page sections" className="absolute left-6 top-[calc(50%+56px)] z-10 hidden -translate-y-1/2 flex-col gap-2 lg:flex xl:left-10">
          {sections.map(([id, label], i) => {
            const on = active === id
            return (
              <a key={id} href={`#${id}`} aria-label={label} aria-current={on ? 'true' : undefined}
                className={`relative font-display font-extrabold tabular-nums leading-none transition-all duration-300 ${on ? 'text-5xl text-white' : 'text-2xl text-slate-500 hover:text-slate-200'}`}>
                {on && <span aria-hidden className="absolute -left-6 right-[-0.5rem] top-1/2 h-[3px] -translate-y-1/2 bg-brand-400" />}
                <span className="relative">{String(i + 1).padStart(2, '0')}</span>
              </a>)
          })}
        </nav>

        {/* centrepiece */}
        <div className="relative z-10 flex justify-center px-4 pt-10 lg:absolute lg:left-[35%] lg:top-[calc(50%+56px)] lg:-translate-x-1/2 lg:-translate-y-1/2 lg:p-0">
          <div className="relative w-[min(78vw,340px)] animate-fadeIn sm:w-[380px] xl:w-[440px]">
            <div aria-hidden className="absolute inset-[6%] rounded-full bg-black/40 blur-3xl lg:hidden" />
            <VerificationDial className="relative h-auto w-full drop-shadow-[0_30px_40px_rgba(0,0,0,0.45)]" />
            {/* floating glass chip: it sits over the sand and orange rings, so the frosted blur is visible */}
            <div className="glass glass-rim absolute -left-[4%] top-[8%] hidden items-center gap-2 rounded-full py-2 pl-2.5 pr-4 text-[11px] font-semibold uppercase tracking-[0.16em] text-white sm:flex">
              <span className="relative flex h-2 w-2"><span className="absolute inline-flex h-full w-full animate-ring rounded-full bg-brand-400" /><span className="relative inline-flex h-2 w-2 rounded-full bg-brand-400" /></span>Live co-pilot
            </div>
          </div>
        </div>

        {/* copy */}
        <div className="relative z-10 px-4 pb-14 pt-10 sm:px-6 lg:ml-[53%] lg:flex lg:min-h-[772px] lg:items-center lg:px-0 lg:pb-16 lg:pt-[128px] lg:pr-24 xl:pr-40">
          <div className="flex gap-6 lg:gap-8">
            <div aria-hidden className="hidden shrink-0 flex-col items-center gap-4 sm:flex">
              <span className="whitespace-nowrap text-[11px] font-semibold uppercase tracking-[0.3em] text-slate-400 [writing-mode:vertical-rl] rotate-180">Live V-CIP co-pilot</span>
              <span className="w-[3px] flex-1 rounded-full bg-brand-400" />
            </div>
            <div className="max-w-xl animate-fadeUp space-y-7">
              <p className="eyebrow sm:hidden">Live V-CIP deepfake co-pilot</p>
              <h1 className="font-display text-[2.4rem] leading-[1.02] tracking-[-0.03em] text-slate-100 sm:text-6xl xl:text-[3.9rem]">
                <span className="font-light">Know whether a </span><span className="font-extrabold">video KYC call</span><span className="font-light"> can be </span><span className="font-extrabold">trusted</span>
                <span className="mt-2 block font-light text-brand-300">before money moves.</span>
              </h1>
              <p className="max-w-lg text-base leading-relaxed text-slate-400 sm:text-lg">Satyapan checks the documents, then gathers independent signals about the live audio and video, and shows a human officer the reasons behind every recommendation. The officer stays in charge throughout.</p>
              <div className="flex flex-wrap gap-3">
                {!user && <><Link to="/login" className={`${btnPrimary} !rounded-md !px-6 !py-3`}>Sign in<ArrowRight className="h-4 w-4" /></Link><Link to="/register" className={`${btnGhost} !rounded-md !px-6 !py-3`}>Create customer account</Link></>}
                {user?.role === 'customer' && <><Link to="/verify" className={`${btnPrimary} !rounded-md !px-6 !py-3`}>Start verification<ArrowRight className="h-4 w-4" /></Link><Link to="/dashboard" className={`${btnGhost} !rounded-md !px-6 !py-3`}>My dashboard</Link></>}
                {user?.role === 'officer' && <Link to="/officer" className={`${btnPrimary} !rounded-md !px-6 !py-3`}>Open review console<ArrowRight className="h-4 w-4" /></Link>}
                {user?.role === 'developer' && <Link to="/developer" className={`${btnPrimary} !rounded-md !px-6 !py-3`}>Open model test lab<ArrowRight className="h-4 w-4" /></Link>}
              </div>
            </div>
          </div>
        </div>

        {/* decorative vertical wordmark + scroll cue */}
        <span aria-hidden className="outline-word pointer-events-none absolute right-2 top-[calc(50%+56px)] hidden -translate-y-1/2 select-none font-display text-[7.5rem] font-extrabold uppercase leading-none tracking-tight [writing-mode:vertical-rl] xl:block">Satyapan</span>
        <a href="#how" aria-label="Scroll to how it works" className="glass-chip absolute bottom-6 right-8 z-10 hidden h-12 w-12 place-items-center rounded-full text-slate-300 transition-colors hover:text-brand-300 lg:grid"><Mouse className="h-5 w-5" strokeWidth={1.6} /></a>
      </section>

      {/* ---------------------------------------------------------------- flow */}
      <section id="how" aria-label="How it works" className="scroll-mt-28 space-y-10">
        <div className="grid gap-6 lg:grid-cols-[1fr_1.2fr] lg:items-end">
          <div><p className="eyebrow mb-4">How it works</p><h2 className="font-display text-4xl font-light leading-[1.05] tracking-tight text-white sm:text-5xl">One flow, <span className="font-extrabold">three safeguards</span></h2></div>
          <p className="max-w-xl text-slate-400 lg:justify-self-end">Documents, then live signals, then a person. Each step has to pass before the next begins.</p>
        </div>
        <ol className="grid gap-4 md:grid-cols-3">
          {flow.map(({ icon: I, t, d }, i) => (
            <li key={t} className="glass-card glass-rim group relative overflow-hidden rounded-[24px] p-7 transition-[transform,box-shadow] duration-300 hover:-translate-y-1 hover:shadow-lift">
              <span aria-hidden className="absolute -right-3 -top-6 font-display text-[7rem] font-extrabold leading-none text-white/[0.04] transition-colors group-hover:text-brand-400/10">{String(i + 1).padStart(2, '0')}</span>
              <span className="relative mb-8 grid h-12 w-12 place-items-center rounded-full border border-brand-400/40 bg-brand-400/10 text-brand-300"><I className="h-5 w-5" /></span>
              <p className="relative text-xs font-semibold uppercase tracking-[0.2em] text-brand-300">Step {i + 1}</p>
              <h3 className="relative mt-2 font-display text-2xl font-semibold text-white">{t}</h3>
              <p className="relative mt-3 text-sm leading-relaxed text-slate-400">{d}</p>
            </li>))}
        </ol>
      </section>

      {/* ---------------------------------------------------------------- families */}
      <section id="families" aria-label="Evidence families" className="scroll-mt-28 space-y-10">
        <div className="grid gap-6 lg:grid-cols-[1fr_1.2fr] lg:items-end">
          <div><p className="eyebrow mb-4">Evidence</p><h2 className="font-display text-4xl font-light leading-[1.05] tracking-tight text-white sm:text-5xl">Six families <span className="font-extrabold">of evidence</span></h2></div>
          <p className="max-w-xl text-slate-400 lg:justify-self-end">No single detector decides. Signals are combined by fixed, published rules, and gaps are reported as gaps, never as suspicion.</p>
        </div>
        <div className="glass-card glass-rim grid gap-px overflow-hidden rounded-[24px] !bg-white/[0.07] sm:grid-cols-2 lg:grid-cols-3">
          {families.map(({ icon: I, t, d }, i) => (
            <article key={t} className="group relative bg-ink-900/95 p-7 transition-colors duration-300 hover:bg-ink-800/95">
              <div className="mb-10 flex items-start justify-between">
                <I className="h-6 w-6 text-brand-400" strokeWidth={1.6} />
                <span className="text-xs font-semibold tabular-nums text-slate-600 transition-colors group-hover:text-brand-300">{String(i + 1).padStart(2, '0')}</span>
              </div>
              <h3 className="flex items-center gap-2 font-display text-xl font-semibold text-white">{t}<ArrowUpRight aria-hidden className="h-4 w-4 -translate-x-1 text-brand-400 opacity-0 transition-all duration-300 group-hover:translate-x-0 group-hover:opacity-100" /></h3>
              <p className="mt-2 text-sm leading-relaxed text-slate-400">{d}</p>
            </article>))}
        </div>
      </section>

      <section id="limits" aria-label="Limits" className="scroll-mt-28">
        <div className="glass-card glass-rim flex flex-col gap-5 rounded-[24px] !border-amber-400/25 p-7 sm:flex-row sm:items-start">
          <span className="grid h-11 w-11 shrink-0 place-items-center rounded-full border border-amber-400/40 text-amber-300"><ShieldAlert className="h-5 w-5" /></span>
          <p className="text-sm leading-relaxed text-amber-100/90">Satyapan assists human review and does not independently establish fraud. Scores are model outputs, not calibrated probabilities of fraud. Document checks cover format, checksum and consistency; they are not a lookup in government databases.</p>
        </div>
      </section>
    </div>
  )
}
