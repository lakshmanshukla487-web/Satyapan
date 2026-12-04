/** Decorative centrepiece for the landing hero: a dial whose six arcs stand for Satyapan's six evidence families.
 *  Purely illustrative (no data, no scores): labels are the real family names from the landing page. */
const families = [
  { label: 'INTEGRITY', color: '#F07855' },
  { label: 'CHALLENGE', color: '#F79C7C' },
  { label: 'LIP SYNC', color: '#7FC8A0' },
  { label: 'VOICE', color: '#E8B65A' },
  { label: 'PULSE', color: '#C7A48C' },
  { label: 'PROVENANCE', color: '#A7ADAC' },
]
const C = 200
const polar = (r: number, deg: number) => {
  const a = ((deg - 90) * Math.PI) / 180
  return [C + r * Math.cos(a), C + r * Math.sin(a)] as const
}
const arc = (r: number, a0: number, a1: number) => {
  const [x0, y0] = polar(r, a0), [x1, y1] = polar(r, a1)
  return `M ${x0.toFixed(2)} ${y0.toFixed(2)} A ${r} ${r} 0 ${a1 - a0 > 180 ? 1 : 0} 1 ${x1.toFixed(2)} ${y1.toFixed(2)}`
}

export function VerificationDial({ className = '' }: { className?: string }) {
  const seg = 360 / families.length, gap = 9
  return (
    <svg viewBox="0 0 400 400" className={className} role="img" aria-label="Six independent evidence families feed every review">
      <defs>
        <radialGradient id="dial-face" cx="50%" cy="40%" r="65%"><stop offset="0%" stopColor="#1f2728" /><stop offset="100%" stopColor="#0d1112" /></radialGradient>
        <linearGradient id="bezel" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stopColor="#4a5455" /><stop offset="50%" stopColor="#252c2d" /><stop offset="100%" stopColor="#3c4344" /></linearGradient>
        <filter id="dial-shadow" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="0" dy="18" stdDeviation="16" floodColor="#000" floodOpacity="0.45" /></filter>
        {families.map((f, i) => <path key={f.label} id={`lbl-${i}`} d={arc(86, i * seg + gap / 2, (i + 1) * seg - gap / 2)} fill="none" />)}
      </defs>
      {/* sand disc and orange disc, as in the layered rings of the reference */}
      <circle cx={C} cy={C} r={198} fill="#E6D2C2" opacity="0.92" />
      <circle cx={C} cy={C} r={156} fill="#F07855" />
      <g filter="url(#dial-shadow)">
        <circle cx={C} cy={C} r={134} fill="url(#bezel)" />
        <circle cx={C} cy={C} r={124} fill="url(#dial-face)" />
      </g>
      {/* minute ticks */}
      {Array.from({ length: 60 }, (_, i) => {
        const [x0, y0] = polar(i % 5 ? 120 : 117, i * 6), [x1, y1] = polar(123, i * 6)
        return <line key={i} x1={x0} y1={y0} x2={x1} y2={y1} stroke="#F4F1EB" strokeOpacity={i % 5 ? 0.12 : 0.35} strokeWidth={i % 5 ? 1 : 1.6} />
      })}
      {/* evidence-family arcs */}
      {families.map((f, i) => (
        <path key={f.label} d={arc(104, i * seg + gap / 2, (i + 1) * seg - gap / 2)} fill="none" stroke={f.color} strokeWidth={7} strokeLinecap="round"
          pathLength={100} strokeDasharray="100" className="animate-drawArc" style={{ animationDelay: `${0.15 + i * 0.12}s` }} />
      ))}
      {families.map((f, i) => (
        <text key={f.label} fontSize="7.5" letterSpacing="1.6" fill="#F4F1EB" fillOpacity="0.55" fontFamily="Inter, sans-serif" fontWeight={600}>
          <textPath href={`#lbl-${i}`} startOffset="50%" textAnchor="middle">{f.label}</textPath>
        </text>
      ))}
      {/* face-scan reticle */}
      {[[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([sx, sy]) => (
        <path key={`${sx}${sy}`} d={`M ${C + sx * 44} ${C + sy * 30} L ${C + sx * 44} ${C + sy * 44} L ${C + sx * 30} ${C + sy * 44}`} fill="none" stroke="#F07855" strokeWidth={2} strokeLinecap="round" />
      ))}
      <text x={C} y={C - 4} textAnchor="middle" fill="#F4F1EB" fontFamily="Manrope, Inter, sans-serif" fontWeight={800} fontSize="34" letterSpacing="-1">V-CIP</text>
      <text x={C} y={C + 16} textAnchor="middle" fill="#F4F1EB" fillOpacity="0.6" fontFamily="Inter, sans-serif" fontWeight={600} fontSize="8" letterSpacing="2.4">LIVE CO-PILOT</text>
      <text x={C} y={C + 66} textAnchor="middle" fill="#F4F1EB" fillOpacity="0.85" fontFamily="Manrope, Inter, sans-serif" fontWeight={800} fontSize="9" letterSpacing="3">SATYAPAN</text>
    </svg>
  )
}
