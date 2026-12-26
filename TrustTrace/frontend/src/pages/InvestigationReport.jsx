import { useState } from 'react'
import { useParams } from 'react-router-dom'
import DomainPanel from '../components/DomainPanel.jsx'
import EvidenceGraph from '../components/EvidenceGraph.jsx'
import IndicatorCard from '../components/IndicatorCard.jsx'
import ScoreGauge from '../components/ScoreGauge.jsx'
import { Chip, ErrorBox, Loading, RISK, RiskBadge, Title, when } from '../components/ui.jsx'
import { useApi } from '../hooks/useApi.js'
import { api } from '../services/api.js'

const CHANNEL = { email: 'Email', linkedin: 'LinkedIn', whatsapp: 'WhatsApp', jd: 'Job description', url: 'URL' }

const Section = ({ title, children }) => <section className="card"><h2 className="card-title">{title}</h2>{children}</section>

function IdentityRow({ label, item }) {
  return (
    <div className="border-t border-line py-2 first:border-0">
      <div className="flex flex-wrap items-center gap-2 text-sm">
        <span className="w-32 text-slate-500">{label}</span><span className="mr-auto break-all">{item.value || 'Not found'}</span><Chip value={item.status} />
      </div>
      {item.note && <p className="text-xs text-slate-500">{item.note}</p>}
    </div>
  )
}

export default function InvestigationReport() {
  const { id } = useParams()
  const { data: r, error, loading } = useApi(() => api.get(id), [id])
  const [done, setDone] = useState({})
  if (loading) return <Loading />
  if (error) return <ErrorBox message={error} />
  const identity = r.identity
  const channel = CHANNEL[r.input_channel] || r.input_channel
  const evidence = r.entities.channel_evidence || []
  const emailLabel = r.input_channel === 'email' ? 'Sender email' : 'Email in content'
  // is_sender is undefined on reports saved before channel-aware reporting
  const emailItem = r.input_channel === 'email' && identity.email.is_sender === false
    ? { value: null, status: 'unavailable', note: 'No sender address was provided.' } : identity.email
  const ai = r.integration_logs.find((l) => l.integration_name === 'LLM')

  return (
    <>
      <Title>{channel} investigation report{r.is_demo ? ' (demo)' : ''}</Title>
      <section className="card flex flex-wrap items-center gap-5 border-l-4" style={{ borderLeftColor: RISK[r.risk_category] }}>
        <ScoreGauge score={r.risk_score} color={RISK[r.risk_category]} inconclusive={r.is_inconclusive} />
        <div className="min-w-[240px] flex-1">
          <div className="flex flex-wrap gap-2"><RiskBadge category={r.risk_category} /><Chip value={r.confidence} label={`${r.confidence} confidence`} color="#3B82F6" /></div>
          <p className="mt-2">{r.summary}</p>
          <p className="mt-2 text-xs text-slate-500">{r.disclaimer}</p>
          <p className="mt-1 text-xs text-slate-500">{when(r.created_at)} · Channel: {channel} · AI analysis: {ai?.status === 'ok' ? 'used' : `${ai?.status} (rule-based analysis used)`}</p>
        </div>
      </section>
      {identity.notes.map((n) => <div key={n} className="rounded-md border border-amber-500/40 bg-amber-500/10 p-3 text-sm text-amber-200">{n}</div>)}

      {evidence.length > 0 && (
        <Section title={`${channel} evidence`}>
          <dl className="grid gap-x-4 gap-y-2 text-sm sm:grid-cols-[220px_1fr]">
            {evidence.map((e) => (
              <div key={e.label} className="contents">
                <dt className="text-slate-500">{e.label}</dt>
                <dd className="break-words">
                  <span className={e.value ? '' : 'text-slate-500'}>{e.value || 'Unavailable (not provided)'}</span>
                  {e.note && <span className="block text-xs text-slate-500">{e.note}</span>}
                </dd>
              </div>
            ))}
          </dl>
        </Section>
      )}

      <div className="grid gap-4 lg:grid-cols-2">
        <Section title="Recruiter and company identity">
          <IdentityRow label="Company" item={identity.company} />
          <IdentityRow label="Recruiter" item={identity.recruiter} />
          {(r.input_channel === 'email' || identity.email.value) && <IdentityRow label={identity.email.is_sender === undefined ? 'Email' : emailLabel} item={emailItem} />}
          <p className="mt-2 text-xs text-slate-500">Official domains ({identity.official_domain_source.replace('_', ' ')}): {identity.official_domains.join(', ') || 'unknown'}</p>
          {identity.urls.map((u) => <div key={u.url} className="mt-1 flex items-center gap-2 text-sm"><span className="w-32 text-slate-500">Link domain</span><span className="mr-auto break-all">{u.domain}</span><Chip value={u.status} /></div>)}
        </Section>
        <Section title="Recommended security actions">
          <ul className="space-y-2">
            {r.recommended_actions.map((a) => (
              <li key={a}><label className="flex cursor-pointer gap-2 text-sm"><input type="checkbox" checked={!!done[a]} onChange={() => setDone({ ...done, [a]: !done[a] })} />
                <span className={done[a] ? 'text-slate-500 line-through' : ''}>{a}</span></label></li>
            ))}
          </ul>
        </Section>
      </div>

      <Section title="Evidence correlation graph">
        {r.correlations.map((c) => (
          <div key={c.id} className="mb-3 rounded-md border border-violet-500/40 bg-violet-500/10 p-3">
            <p className="text-sm font-semibold text-violet-300">{c.title}</p><p className="text-sm text-slate-300">{c.explanation}</p>
            <p className="text-xs text-slate-500">Signals: {c.signals.map((s) => s.replaceAll('_', ' ')).join(' + ')}</p>
          </div>
        ))}
        {!r.correlations.length && <p className="mb-3 text-sm text-slate-400">No multi-signal attack pattern was detected.</p>}
        <EvidenceGraph nodes={r.graph.nodes} edges={r.graph.edges} />
      </Section>

      <h2 className="card-title">Findings ({r.findings.length})</h2>
      <div className="grid gap-4 lg:grid-cols-2">{r.findings.map((f) => <IndicatorCard key={f.id} f={f} />)}</div>
      {!r.findings.length && <p className="text-sm text-slate-400">No indicators fired. This is not proof that the opportunity is genuine.</p>}

      <Section title="Domain and URL intelligence"><DomainPanel reports={r.domain_reports} /></Section>

      <Section title="Score breakdown (provisional weights)">
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead><tr><th className="th">Signal</th><th className="th">Base</th><th className="th">Applied</th><th className="th">Note</th></tr></thead>
            <tbody>{r.score_breakdown.map((b, i) => <tr key={i}><td className="td">{b.indicator}</td><td className="td">{b.base_weight}</td><td className="td">{b.applied}</td><td className="td text-slate-400">{b.note}</td></tr>)}</tbody>
          </table>
        </div>
        {!r.score_breakdown.length && <p className="text-sm text-slate-400">No weighted signals.</p>}
      </Section>

      <Section title="Submitted content (redacted)"><pre className="whitespace-pre-wrap break-words font-mono text-xs text-slate-300">{r.redacted_message || r.submitted_url || 'No free text was submitted.'}</pre></Section>
    </>
  )
}
