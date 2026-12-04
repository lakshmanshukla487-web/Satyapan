import { useId } from 'react'

/** Satyapan brand palette (from the brand sheet). */
export const BRAND = { carbon: '#0F1114', ivory: '#F4EEE7', coral: '#F47A59', mint: '#82CBA8', sand: '#D9B47A' }

const C = 50
const HEX = Array.from({ length: 6 }, (_, i) => {
  const a = ((-90 + i * 60) * Math.PI) / 180
  return `${(C + 43 * Math.cos(a)).toFixed(2)},${(C + 43 * Math.sin(a)).toFixed(2)}`
}).join(' ')
const CUTS = [-70, 20, 110, 200] // pinwheel cut directions (degrees, clockwise from 3 o'clock)
const OFF = 9 // each cut is shifted sideways off the centre, so the segments hook around the core like the brand mark
const rad = (d: number) => (d * Math.PI) / 180
const cutStart = (a: number) => [C + OFF * Math.cos(rad(a + 90)), C + OFF * Math.sin(rad(a + 90))] as const
const cutEnd = (a: number) => { const [x, y] = cutStart(a); return [x + 90 * Math.cos(rad(a)), y + 90 * Math.sin(rad(a))] as const }
const f = (p: readonly [number, number]) => `${p[0].toFixed(2)},${p[1].toFixed(2)}`
/** Region between cut i and the next cut (clockwise). */
const region = (i: number) => {
  const a = CUTS[i], b = CUTS[(i + 1) % 4] + (i === 3 ? 360 : 0)
  const mid = [C + 120 * Math.cos(rad((a + b) / 2)), C + 120 * Math.sin(rad((a + b) / 2))] as const
  return [[C, C] as const, cutStart(a), cutEnd(a), mid, cutEnd(b), cutStart(b)].map(f).join(' ')
}

/** The hexagon mark: two ivory and two coral segments around a carbon core with a check. `brackets` adds the scan corners. */
export function LogoMark({ size = 36, brackets = false, className = '', title = 'Satyapan' }: { size?: number; brackets?: boolean; className?: string; title?: string }) {
  const id = useId().replace(/:/g, '')
  const vb = brackets ? '-14 -14 128 128' : '0 0 100 100'
  return (
    <svg viewBox={vb} width={size} height={size} className={className} role="img" aria-label={title}>
      <defs>
        <mask id={`m${id}`} maskUnits="userSpaceOnUse" x="-20" y="-20" width="140" height="140">
          <rect x="-20" y="-20" width="140" height="140" fill="#fff" />
          {CUTS.map((a) => { const [x1, y1] = cutStart(a), [x2, y2] = cutEnd(a); return <line key={a} x1={x1} y1={y1} x2={x2} y2={y2} stroke="#000" strokeWidth="4.5" /> })}
          <rect x="31" y="31" width="38" height="38" rx="7" transform={`rotate(14 ${C} ${C})`} fill="#000" />
        </mask>
      </defs>
      <g mask={`url(#m${id})`} strokeLinejoin="round">
        {CUTS.map((a, i) => {
          const fill = i % 2 === 0 ? BRAND.coral : BRAND.ivory
          const clip = `c${id}${i}`
          return (
            <g key={a}>
              <clipPath id={clip}><polygon points={region(i)} /></clipPath>
              <polygon points={HEX} fill={fill} stroke={fill} strokeWidth="7" clipPath={`url(#${clip})`} />
            </g>)
        })}
      </g>
      <rect x="34" y="34" width="32" height="32" rx="6" transform={`rotate(14 ${C} ${C})`} fill={BRAND.carbon} />
      <path d="M40.5 50.5 L47 57 L60.5 43.5" fill="none" stroke={BRAND.ivory} strokeWidth="4.6" strokeLinecap="round" strokeLinejoin="round" />
      {brackets && <g fill="none" strokeWidth="4" strokeLinecap="round">
        <path d="M-8 12 V-8 H12" stroke={BRAND.ivory} strokeOpacity="0.75" />
        <path d="M88 -8 H108 V12" stroke="#8A8F93" />
        <path d="M-8 88 V108 H12" stroke="#8A8F93" />
        <path d="M88 108 H108 V88" stroke="#8A8F93" />
      </g>}
    </svg>
  )
}

/** "SATYAPAN" with the brand's crossbar-less A (Λ) and the coral triangle in the middle A, plus the optional tagline. */
export function Wordmark({ height = 20, tagline = true, className = '' }: { height?: number; tagline?: boolean; className?: string }) {
  const letters = ['S', 'A', 'T', 'Y', 'A', 'P', 'A', 'N']
  const step = 34, w = step * letters.length
  const h = tagline ? 64 : 44
  return (
    <svg viewBox={`0 0 ${w} ${h}`} height={height} width={(height * w) / h} className={className} role="img" aria-label="Satyapan">
      {letters.map((l, i) => {
        const x = i * step + step / 2
        if (l !== 'A') return <text key={i} x={x} y="38" textAnchor="middle" fontFamily="Manrope, Inter, sans-serif" fontWeight={500} fontSize="44" fill={BRAND.ivory}>{l}</text>
        return (
          <g key={i}>
            <path d={`M${x - 15} 38 L${x} 6.5 L${x + 15} 38`} fill="none" stroke={BRAND.ivory} strokeWidth="5.2" strokeLinejoin="miter" />
            {i === 4 && <path d={`M${x - 6.5} 38 L${x} 24 L${x + 6.5} 38 Z`} fill={BRAND.coral} />}
          </g>)
      })}
      {tagline && <text x={w / 2} y="61" textAnchor="middle" fontFamily="Inter, sans-serif" fontWeight={500} fontSize="11" letterSpacing="6.5" fill="#A7ADAC">VERIFY · TRUST · PROTECT</text>}
    </svg>
  )
}
