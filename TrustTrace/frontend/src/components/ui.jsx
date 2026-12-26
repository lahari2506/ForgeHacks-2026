export const RISK = {
  'LOW CONCERN': '#10B981', 'MODERATE CONCERN': '#F59E0B', 'HIGH CONCERN': '#F97316',
  'CRITICAL CONCERN': '#EF4444', INCONCLUSIVE: '#64748B',
}
const STATUS = { verified: '#10B981', ok: '#10B981', configured: '#10B981', enabled: '#10B981', flagged: '#EF4444', error: '#F97316',
  unverified: '#94A3B8', unavailable: '#94A3B8', skipped: '#94A3B8', disabled: '#94A3B8',
  low: '#10B981', medium: '#F59E0B', high: '#F97316', critical: '#EF4444',
  direct_evidence: '#3B82F6', ai_interpretation: '#8B5CF6' }

export function Chip({ value, color = STATUS[value] || '#94A3B8', label }) {
  return <span className="chip" style={{ color, borderColor: color + '66', background: color + '14' }}>{label || String(value).replaceAll('_', ' ')}</span>
}
export const RiskBadge = ({ category }) => <Chip value={category} color={RISK[category]} />
export const ErrorBox = ({ message }) => message ? <div role="alert" className="rounded-md border border-red-500/40 bg-red-500/10 p-3 text-sm text-red-300">{message}</div> : null
export const Loading = () => <p className="text-sm text-slate-400">Loading…</p>
export const Title = ({ children, action }) => <div className="flex flex-wrap items-center justify-between gap-3"><h1 className="text-xl font-semibold">{children}</h1>{action}</div>
export const when = (iso) => new Date(iso).toLocaleString()
