import { History, LayoutDashboard, SearchCheck, Settings, ShieldCheck } from 'lucide-react'
import { Suspense } from 'react'
import { NavLink, Outlet } from 'react-router-dom'
import { Loading } from './ui.jsx'

const LINKS = [['/', 'Dashboard', LayoutDashboard], ['/investigate', 'New Investigation', SearchCheck],
  ['/history', 'History', History], ['/settings', 'Settings', Settings]]

export default function Layout() {
  return (
    <div className="min-h-screen md:flex">
      <aside className="border-b border-line bg-panel md:w-56 md:shrink-0 md:border-b-0 md:border-r">
        <div className="flex items-center gap-2 p-4 text-lg font-semibold"><ShieldCheck className="text-blue-500" /> TrustTrace</div>
        <nav className="flex gap-1 overflow-x-auto px-2 pb-2 md:flex-col">
          {LINKS.map(([to, label, Icon]) => (
            <NavLink key={to} to={to} end={to === '/'} className={({ isActive }) =>
              `flex items-center gap-2 whitespace-nowrap rounded-md px-3 py-2 text-sm transition-colors ${isActive ? 'bg-blue-600/15 text-blue-300' : 'text-slate-400 hover:bg-line'}`}>
              <Icon size={16} /> {label}
            </NavLink>
          ))}
        </nav>
      </aside>
      <main className="min-w-0 flex-1 p-4 md:p-6"><div className="mx-auto max-w-6xl space-y-4"><Suspense fallback={<Loading />}><Outlet /></Suspense></div></main>
    </div>
  )
}
