import { Chip } from './ui.jsx'

export default function IndicatorCard({ f }) {
  return (
    <article className="card">
      <div className="flex flex-wrap items-center gap-2">
        <h3 className="mr-auto text-sm font-semibold">{f.indicator_name}</h3>
        <Chip value={f.severity} /><Chip value={f.evidence_type} /><Chip value={f.verification_status} />
      </div>
      {f.excerpt && <blockquote className="mt-2 break-words border-l-2 border-blue-500 pl-3 font-mono text-xs text-slate-300">{f.excerpt}</blockquote>}
      <p className="mt-2 text-sm text-slate-400">{f.explanation}</p>
      <p className="mt-2 text-xs text-slate-500">Confidence {Math.round(f.confidence * 100)}% · {f.detection_method.replaceAll('+', ' + ')} · {f.source_module.replaceAll('+', ' + ')}</p>
    </article>
  )
}
