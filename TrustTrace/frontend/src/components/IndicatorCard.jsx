import { Chip } from './ui.jsx'

export default function IndicatorCard({ f }) {
  const facts = [['Severity', <Chip value={f.severity} />], ['Confidence', `${Math.round(f.confidence * 100)}%`],
    ['Status', <Chip value={f.verification_status} />], ['Detected by', f.detection_method.replaceAll('_', ' ').replaceAll('+', ' + ')]]
  return (
    <article className="card flex flex-col gap-3">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <h3 className="text-sm font-semibold">{f.indicator_name}</h3><Chip value={f.evidence_type} />
      </div>
      <dl className="grid grid-cols-2 gap-2 text-xs">
        {facts.map(([k, v]) => <div key={k}><dt className="text-slate-500">{k}</dt><dd className="mt-0.5 text-slate-200">{v}</dd></div>)}
      </dl>
      {f.excerpt && <blockquote className="break-words border-l-2 border-blue-500 bg-ink/60 py-1.5 pl-3 pr-2 font-mono text-xs text-slate-300">{f.excerpt}</blockquote>}
      <p className="text-sm text-slate-400">{f.explanation}</p>
      <p className="mt-auto text-xs text-slate-500">Source: {f.source_module.replaceAll('+', ' + ')}</p>
    </article>
  )
}
