import { Link } from 'react-router-dom'
import { btnPrimary } from '../components/ui'
export default function NotFoundPage() {
  return (
    <div className="relative grid place-items-center overflow-hidden py-20 text-center sm:py-28">
      <span aria-hidden className="outline-word pointer-events-none absolute select-none font-display text-[10rem] font-extrabold leading-none sm:text-[16rem]">404</span>
      <div className="relative space-y-5">
        <p className="eyebrow justify-center">Error 404</p>
        <h1 className="font-display text-4xl text-white sm:text-5xl"><span className="font-light">Page </span><span className="font-extrabold">not found</span></h1>
        <p className="text-slate-400">The address does not match any Satyapan page.</p>
        <Link to="/" className={btnPrimary}>Go home</Link>
      </div>
    </div>
  )
}
