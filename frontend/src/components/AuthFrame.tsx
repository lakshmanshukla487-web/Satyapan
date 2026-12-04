import type { ReactNode } from 'react'
import { Check } from 'lucide-react'
import { VerificationDial } from './VerificationDial'

const points = [
  'Documents are checked before the camera starts.',
  'An officer approves every challenge you are asked to do.',
  'Video and audio are analysed, not stored.',
]

/** Shared presentation for the sign-in and registration screens: a branded sand/charcoal panel beside the form. */
export function AuthFrame({ eyebrow, title, children, footer }: { eyebrow: string; title: ReactNode; children: ReactNode; footer?: ReactNode }) {
  return (
    <div className="mx-auto grid max-w-6xl items-stretch gap-6 lg:grid-cols-[1.05fr_1fr] lg:gap-10">
      <aside className="glass-rim relative hidden min-h-[560px] overflow-hidden rounded-[26px] border border-white/[0.06] bg-ink-800 lg:block">
        <div aria-hidden className="absolute inset-y-0 left-[30%] w-[40%] bg-gradient-to-b from-sand-300 via-sand-400 to-sand-500" />
        <div aria-hidden className="shell-surface absolute right-[62%] top-1/2 aspect-square h-[130%] -translate-y-1/2 rounded-full" />
        <div aria-hidden className="shell-surface absolute left-[62%] top-1/2 aspect-square h-[130%] -translate-y-1/2 rounded-full" />
        <VerificationDial className="absolute left-1/2 top-[36%] w-[58%] max-w-[380px] -translate-x-1/2 -translate-y-1/2 drop-shadow-[0_30px_40px_rgba(0,0,0,0.45)]" />
        <div className="glass absolute inset-x-4 bottom-4 rounded-[20px] p-6">
          <h2 className="max-w-sm font-display text-3xl leading-tight text-white"><span className="font-light">Trusted video KYC, </span><span className="font-extrabold">with a person in control.</span></h2>
          <ul className="mt-5 space-y-2.5 text-sm text-slate-300">
            {points.map((p) => <li key={p} className="flex gap-3"><span className="mt-0.5 grid h-5 w-5 shrink-0 place-items-center rounded-full bg-brand-400/15 text-brand-300"><Check className="h-3 w-3" /></span>{p}</li>)}
          </ul>
        </div>
      </aside>
      <div className="flex flex-col justify-center py-2 lg:py-6">
        <div className="glass-card glass-rim mx-auto w-full max-w-md space-y-6 rounded-[26px] p-6 sm:p-8">
          <div>
            <p className="eyebrow mb-4">{eyebrow}</p>
            <h1 className="font-display text-4xl leading-[1.05] tracking-tight text-white sm:text-5xl">{title}</h1>
          </div>
          {children}
          {footer && <div className="border-t border-white/[0.07] pt-5 text-sm text-slate-400">{footer}</div>}
        </div>
      </div>
    </div>
  )
}
