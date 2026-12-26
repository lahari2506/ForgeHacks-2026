export const RISK = {
  'LOW CONCERN': '#10B981', 'MODERATE CONCERN': '#F59E0B', 'HIGH CONCERN': '#F97316',
  'CRITICAL CONCERN': '#EF4444', INCONCLUSIVE: '#94A3B8',
}
export const VERIFICATION = {
  verified: ['VERIFIED', '#10B981', 'Confirmed by a successful external check (DNS, TLS, RDAP). It covers only that check.'],
  domain_match: ['DOMAIN MATCH', '#38BDF8', 'Matches the supplied or configured official domain; does not independently confirm ownership, email authentication, or recruiter employment.'],
  flagged: ['FLAGGED', '#EF4444', 'A mismatch, impersonation or threat indicator was detected.'],
  unverified: ['UNVERIFIED', '#94A3B8', 'There is not enough evidence to verify this.'],
  unavailable: ['UNAVAILABLE', '#A8A29E', 'The check was skipped or could not be performed.'],
}
const STATUS = { ok: '#10B981', configured: '#38BDF8', enabled: '#38BDF8', error: '#F97316', skipped: '#A8A29E', disabled: '#A8A29E',
  low: '#10B981', medium: '#F59E0B', high: '#F97316', critical: '#EF4444', direct_evidence: '#3B82F6', ai_interpretation: '#8B5CF6',
  ...Object.fromEntries(Object.entries(VERIFICATION).map(([k, v]) => [k, v[1]])) }

export function Chip({ value, color = STATUS[value] || '#94A3B8', label, title = VERIFICATION[value]?.[2] }) {
  return <span className="chip" title={title} style={{ color, borderColor: color + '66', background: color + '14' }}>
    {label || VERIFICATION[value]?.[0] || String(value).replaceAll('_', ' ')}</span>
}
export const RiskBadge = ({ category }) => <Chip value={category} color={RISK[category]} />
export const ErrorBox = ({ message }) => message ? <div role="alert" className="rounded-md border border-red-500/40 bg-red-500/10 p-3 text-sm text-red-300">{message}</div> : null
export const Loading = () => <p role="status" className="text-sm text-slate-400">Loading…</p>
export const Title = ({ children, action, sub }) => (
  <header className="flex flex-wrap items-center justify-between gap-3">
    <div><h1 className="text-2xl font-semibold tracking-tight">{children}</h1>{sub && <p className="mt-1 text-sm text-slate-400">{sub}</p>}</div>
    {action}
  </header>
)
export const Empty = ({ title, children }) => (
  <div className="py-8 text-center"><p className="font-medium text-slate-300">{title}</p><div className="mt-2 text-sm text-slate-400">{children}</div></div>
)
export const when = (iso) => new Date(iso).toLocaleString()
