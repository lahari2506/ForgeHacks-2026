import { Chip } from './ui.jsx'

function describe(name, r) {
  if (r.status !== 'ok') return `${r.status === 'skipped' ? 'Skipped' : 'Not completed'}: ${r.note || r.reason || 'no result'}`
  if (name === 'DNS') return `A: ${r.a.length ? r.a.join(', ') : 'none'} · MX: ${r.mx.length ? 'present' : 'none'} · SPF: ${r.spf ? 'present' : 'none'}`
  if (name === 'TLS') return r.valid ? `Valid until ${r.expires} · ${r.issuer}` : `Invalid: ${r.error}`
  if (name === 'RDAP') return `Registered ${r.registered} (${r.age_days} days ago)`
  return r.listed ? `LISTED ${(r.threats || []).join(', ')}` : 'Not listed (this does not prove it is harmless)'
}

export default function DomainPanel({ reports }) {
  if (!reports.length) return <p className="text-sm text-slate-400">No URL was submitted or found, so no domain checks ran.</p>
  return (
    <div className="space-y-4">
      {reports.map((d) => (
        <div key={d.url} className="rounded-md border border-line p-3">
          <p className="break-all font-mono text-sm text-blue-300">{d.url}</p>
          <dl className="mt-2 grid gap-x-4 gap-y-2 text-sm sm:grid-cols-[150px_1fr]">
            <dt className="text-slate-500">URL structure</dt><dd>{d.structure_flags.join('; ') || 'No structural warnings'}</dd>
            <dt className="text-slate-500">Lookalike check</dt><dd>{d.lookalike || 'No match against the known-brand list'}</dd>
            {d.guard.allowed === false && <><dt className="text-slate-500">SSRF guard</dt><dd className="text-amber-400">Not contacted: {d.guard.reason}</dd></>}
            {d.final_url && <><dt className="text-slate-500">Redirects to</dt><dd className="break-all">{d.final_url}</dd></>}
            {[['DNS', d.dns], ['TLS', d.tls], ['RDAP', d.rdap], ['Safe Browsing', d.safe_browsing], ['URLhaus', d.urlhaus]].map(([name, r]) => (
              <div key={name} className="contents">
                <dt className="text-slate-500">{name}</dt>
                <dd className="break-words"><Chip value={r.verification_status || 'unavailable'} /> <span className="ml-2 text-slate-400">{describe(name, r)}</span></dd>
              </div>
            ))}
          </dl>
        </div>
      ))}
    </div>
  )
}
