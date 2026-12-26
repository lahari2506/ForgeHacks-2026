import { useState } from 'react'
import { useParams } from 'react-router-dom'
import DomainPanel from '../components/DomainPanel.jsx'
import EvidenceGraph from '../components/EvidenceGraph.jsx'
import IndicatorCard from '../components/IndicatorCard.jsx'
import ScoreBreakdown from '../components/ScoreBreakdown.jsx'
import ScoreGauge from '../components/ScoreGauge.jsx'
import { Chip, ErrorBox, Loading, RISK, RiskBadge, Title, when } from '../components/ui.jsx'
import { useApi } from '../hooks/useApi.js'
import { api } from '../services/api.js'

const Section = ({ title, children }) => <section className="card"><h2 className="card-title">{title}</h2>{children}</section>

function IdentityRow({ label, value, status, note }) {
  return (
    <div className="border-t border-line py-2.5 first:border-0">
      <div className="flex flex-wrap items-center gap-2 text-sm">
        <span className="w-28 text-slate-500">{label}</span><span className="mr-auto min-w-0 break-all">{value || 'Not found'}</span><Chip value={status} />
      </div>
      {note && <p className="mt-1 text-xs text-slate-500">{note}</p>}
    </div>
  )
}

function Metric({ name, help, children }) {
  return (
    <div className="rounded-md border border-line bg-ink/50 p-3">
      <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">{name}</p>
      <div className="mt-1.5">{children}</div>
      <p className="mt-1.5 text-xs leading-relaxed text-slate-400">{help}</p>
    </div>
  )
}

export default function InvestigationReport() {
  const { id } = useParams()
  const { data: r, error, loading } = useApi(() => api.get(id), [id])
  const [done, setDone] = useState({})
  const [chain, setChain] = useState(null)
  if (loading) return <Loading />
  if (error) return <ErrorBox message={error} />
  const identity = r.identity
  const ai = r.integration_logs.find((l) => l.integration_name === 'LLM')
  const help = r.metric_explanations

  return (
    <>
      <Title sub={`${when(r.created_at)} · ${r.input_channel} · AI analysis: ${ai?.status === 'ok' ? 'used' : `${ai?.status} (rule-based analysis used)`}`}>
        Investigation report{r.is_demo ? ' (demo)' : ''}
      </Title>
      <section className="card border-l-4" style={{ borderLeftColor: RISK[r.risk_category] }}>
        <div className="flex flex-wrap items-start gap-4">
          <ScoreGauge score={r.risk_score} color={RISK[r.risk_category]} inconclusive={r.is_inconclusive} />
          <div className="grid min-w-[260px] flex-1 gap-3 md:grid-cols-3">
            <Metric name="Risk score" help={help.risk_score}><p className="text-xl font-semibold">{r.is_inconclusive ? 'Not scored' : `${r.risk_score} / 100`}</p></Metric>
            <Metric name="Classification" help={help.classification}><RiskBadge category={r.risk_category} /></Metric>
            <Metric name="Evidence confidence" help={help.evidence_confidence}><Chip value={r.confidence} label={`${r.confidence} confidence`} color="#3B82F6" /></Metric>
          </div>
        </div>
      </section>

      <Section title="Executive summary"><p className="leading-relaxed">{r.executive_summary}</p><p className="mt-2 text-xs text-slate-500">{r.disclaimer}</p></Section>
      {identity.notes.map((n) => <div key={n} className="rounded-md border border-amber-500/40 bg-amber-500/10 p-3 text-sm text-amber-200">{n}</div>)}

      <Section title="Company and recruiter identity">
        <IdentityRow label="Company" {...identity.company} />
        <IdentityRow label="Recruiter" {...identity.recruiter} />
        <IdentityRow label="Email domain" value={identity.email.value && `${identity.email.domain} (${identity.email.value})`} status={identity.email.status} note={identity.email.note} />
        {identity.urls.map((u) => <IdentityRow key={u.url} label="Link domain" value={u.domain} status={u.status} note={u.note} />)}
        {!identity.urls.length && <IdentityRow label="Link domain" status="unverified" note="No application URL was found." />}
        <p className="mt-2 text-xs text-slate-500">Official domains ({identity.official_domain_source.replace('_', ' ')}): {identity.official_domains.join(', ') || 'unknown'}</p>
      </Section>

      <Section title="Evidence correlation graph">
        {r.correlations.length > 0 ? (
          <div className="mb-4 grid gap-3 md:grid-cols-3">
            {r.correlations.map((c) => (
              <button key={c.id} aria-pressed={chain === c.id} onClick={() => setChain(chain === c.id ? null : c.id)}
                className={`rounded-md border p-3 text-left transition-colors ${chain === c.id ? 'border-violet-400 bg-violet-500/20' : 'border-violet-500/40 bg-violet-500/10 hover:border-violet-400'}`}>
                <p className="text-sm font-semibold text-violet-300">{c.title}</p><p className="mt-1 text-sm text-slate-300">{c.explanation}</p>
                <p className="mt-2 text-xs text-slate-400">Signals: {c.signals.map((s) => s.replaceAll('_', ' ')).join(' + ')}</p>
              </button>
            ))}
          </div>
        ) : <p className="mb-3 text-sm text-slate-400">No multi-signal attack pattern was detected.</p>}
        <EvidenceGraph nodes={r.graph.nodes} edges={r.graph.edges} highlight={chain && `chain:${chain}`} />
      </Section>

      <h2 className="card-title !mb-0 pt-2">Findings ({r.findings.length})</h2>
      <div className="grid gap-4 md:grid-cols-2">{r.findings.map((f) => <IndicatorCard key={f.id} f={f} />)}</div>
      {!r.findings.length && <p className="text-sm text-slate-400">No indicators fired. This is not proof that the opportunity is genuine.</p>}

      <Section title="Domain and URL intelligence"><DomainPanel reports={r.domain_reports} /></Section>

      <Section title="Score breakdown"><ScoreBreakdown rows={r.score_breakdown} math={r.score_math} inconclusive={r.is_inconclusive} note={r.weights_note} /></Section>

      <Section title="Recommended security actions">
        <ul className="space-y-2">
          {r.recommended_actions.map((a) => (
            <li key={a}><label className="flex cursor-pointer gap-2 text-sm"><input type="checkbox" className="mt-1" checked={!!done[a]} onChange={() => setDone({ ...done, [a]: !done[a] })} />
              <span className={done[a] ? 'text-slate-500 line-through' : ''}>{a}</span></label></li>
          ))}
        </ul>
      </Section>

      <Section title="Submitted content (redacted)"><pre className="whitespace-pre-wrap break-words font-mono text-xs text-slate-300">{r.redacted_message || r.submitted_url}</pre></Section>
    </>
  )
}
