/** Design tokens: charcoal "ink" surfaces on a warm sand canvas, a burnt-orange accent, Manrope (display) + Inter (text).
 *  The `brand`, `ink`, `slate` and `cyan` scales are re-pointed here so every existing page picks up the theme without
 *  touching its logic: `cyan` was the "active / live" accent and is now the orange accent family. */
const orange = { 50: '#FEF3EE', 100: '#FDE3D8', 200: '#FBC7B3', 300: '#F79C7C', 400: '#F07855', 500: '#E0613E', 600: '#C04D2D', 700: '#9A3C23', 800: '#7A311F', 900: '#5E2717', 950: '#33130A' }
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        ink: { 950: '#0B0F10', 900: '#111617', 800: '#1B2223', 700: '#252C2D', 600: '#343C3D', 500: '#4A5455' },
        brand: { ...orange, indigo: '#C7A48C' },
        cyan: orange,
        sand: { 200: '#E8D6C8', 300: '#D9BFAB', 400: '#C7A48C', 500: '#B48C72', 600: '#93705A' },
        // Neutral greys tuned to the charcoal surfaces (the default slate is too blue for this palette).
        slate: { 50: '#F7F5F1', 100: '#F4F1EB', 200: '#E3E1DC', 300: '#C8CBC8', 400: '#A7ADAC', 500: '#7F8786', 600: '#5B6262', 700: '#3C4344', 800: '#252C2D', 900: '#1B2223', 950: '#111617' },
      },
      fontFamily: {
        sans: ['Inter', '"IBM Plex Sans"', 'system-ui', 'sans-serif'],
        display: ['Manrope', 'Inter', 'system-ui', 'sans-serif'],
        mono: ['"JetBrains Mono"', '"IBM Plex Mono"', 'ui-monospace', 'monospace'],
      },
      boxShadow: {
        card: '0 1px 0 0 rgba(255,255,255,0.035) inset, 0 18px 40px -24px rgba(0,0,0,0.7)',
        lift: '0 1px 0 0 rgba(255,255,255,0.05) inset, 0 26px 50px -24px rgba(0,0,0,0.85)',
        glow: '0 10px 30px -12px rgba(240,120,85,0.55)',
        danger: '0 0 0 1px rgba(248,113,113,0.3), 0 10px 30px -10px rgba(248,113,113,0.35)',
        shell: '0 40px 80px -30px rgba(60,35,20,0.55), 0 12px 30px -12px rgba(60,35,20,0.35)',
      },
      keyframes: {
        fadeUp: { '0%': { opacity: '0', transform: 'translateY(8px)' }, '100%': { opacity: '1', transform: 'translateY(0)' } },
        fadeIn: { '0%': { opacity: '0' }, '100%': { opacity: '1' } },
        ring: { '0%': { transform: 'scale(0.9)', opacity: '0.7' }, '100%': { transform: 'scale(1.6)', opacity: '0' } },
        drawArc: { '0%': { strokeDashoffset: '100' }, '100%': { strokeDashoffset: '0' } },
        growX: { '0%': { transform: 'scaleX(0)' }, '100%': { transform: 'scaleX(1)' } },
        slideDown: { '0%': { opacity: '0.4', transform: 'translateY(-6px)' }, '100%': { opacity: '1', transform: 'translateY(0)' } },
      },
      animation: {
        fadeUp: 'fadeUp .5s cubic-bezier(.2,.7,.2,1) both',
        fadeIn: 'fadeIn .4s ease-out both',
        ring: 'ring 1.6s ease-out infinite',
        drawArc: 'drawArc 1.4s cubic-bezier(.3,.7,.2,1) both',
        slideDown: 'slideDown .22s ease-out both',
      },
    },
  },
  plugins: [],
}
