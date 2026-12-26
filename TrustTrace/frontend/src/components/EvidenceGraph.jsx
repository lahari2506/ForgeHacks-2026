import { useState } from 'react'
import { VERIFICATION } from './ui.jsx'

const COLUMN = { Company: 0, Message: 1, Recruiter: 1, EmailDomain: 2, ApplicationURL: 2, MessageIndicator: 3, Correlation: 4 }
const TYPE = { Company: 'Claimed company', Message: 'Message', Recruiter: 'Recruiter', EmailDomain: 'Email domain',
  ApplicationURL: 'Link domain', MessageIndicator: 'Signal', Correlation: 'Attack pattern' }
const EDGE = {
  TRIGGERS: ['#F59E0B', 'Triggers'], CORROBORATES: ['#8B5CF6', 'Corroborates a pattern', 2.5],
  MISMATCHES: ['#EF4444', 'Mismatches', 2], MATCHES: ['#38BDF8', 'Domain match'], UNVERIFIED: ['#94A3B8', 'Unverified', 1.5, '5 4'],
}
const OTHER = '#475569'
const W = 190, H = 58, GX = 64, GY = 22

// Break a label into at most two lines so it stays readable.
function wrap(text, size = 27) {
  const lines = ['']
  for (const word of text.split(' ')) {
    const last = lines[lines.length - 1]
    if (!last) lines[lines.length - 1] = word
    else if (last.length + word.length < size) lines[lines.length - 1] = `${last} ${word}`
    else lines.push(word)
  }
  const out = lines.slice(0, 2).map((l) => (l.length > size ? l.slice(0, size - 1) + '…' : l))
  if (lines.length > 2) out[1] = out[1].slice(0, size - 1) + '…'
  return out
}

export default function EvidenceGraph({ nodes, edges, highlight }) {
  const [hover, setHover] = useState(null)
  const active = hover || highlight
  const columns = [0, 1, 2, 3, 4].map((c) => nodes.filter((n) => COLUMN[n.type] === c)).filter((c) => c.length)
  const height = Math.max(...columns.map((c) => c.length)) * (H + GY) + GY
  const width = columns.length * (W + GX) - GX + 4
  const pos = {}
  columns.forEach((col, x) => col.forEach((n, y) => {
    pos[n.id] = { x: 2 + x * (W + GX), y: (height - col.length * (H + GY) + GY) / 2 + y * (H + GY) }
  }))
  const byId = Object.fromEntries(nodes.map((n) => [n.id, n]))
  const shown = active ? edges.filter((e) => e.source === active || e.target === active) : edges
  const linked = new Set(shown.flatMap((e) => [e.source, e.target]))

  return (
    <div>
      <div className="mb-3 flex flex-wrap gap-x-4 gap-y-1 text-xs text-slate-400">
        {Object.entries(EDGE).map(([key, [color, label, , dash]]) => (
          <span key={key} className="flex items-center gap-1.5"><svg width="22" height="6"><line x1="0" y1="3" x2="22" y2="3" stroke={color} strokeWidth="2" strokeDasharray={dash} /></svg>{label}</span>
        ))}
        <span className="flex items-center gap-1.5"><span className="h-3 w-4 rounded-sm border border-slate-300" />Direct evidence</span>
        <span className="flex items-center gap-1.5"><span className="h-3 w-4 rounded-sm border border-dashed border-violet-400" />AI interpretation</span>
      </div>
      <div className="overflow-x-auto">
        <svg width="100%" style={{ maxWidth: width, minWidth: Math.min(width, 860) }} viewBox={`0 0 ${width} ${height}`} role="img" aria-label="Evidence correlation graph">
          {edges.map((e, i) => {
            const a = pos[e.source], b = pos[e.target]
            const forward = a.x < b.x
            const x1 = a.x + (forward ? W : 0), x2 = b.x + (forward ? 0 : W), y1 = a.y + H / 2, y2 = b.y + H / 2
            const on = !active || e.source === active || e.target === active
            const [color, , stroke = 1.5, dash] = EDGE[e.relation] || [OTHER]
            return (
              <path key={i} d={`M${x1},${y1} C${(x1 + x2) / 2},${y1} ${(x1 + x2) / 2},${y2} ${x2},${y2}`} fill="none"
                stroke={color} strokeWidth={stroke} strokeDasharray={dash} opacity={on ? 0.85 : 0.08}>
                <title>{`${byId[e.source].label} ${e.relation} ${byId[e.target].label}`}</title>
              </path>
            )
          })}
          {nodes.map((n) => {
            const chain = n.type === 'Correlation'
            const ai = n.evidence_type === 'ai_interpretation'
            const [status, color] = VERIFICATION[n.verification_status] || VERIFICATION.unverified
            const lines = wrap(n.label)
            return (
              <g key={n.id} transform={`translate(${pos[n.id].x},${pos[n.id].y})`} tabIndex="0" className="cursor-pointer"
                opacity={!active || n.id === active || linked.has(n.id) ? 1 : 0.3}
                onMouseEnter={() => setHover(n.id)} onMouseLeave={() => setHover(null)} onFocus={() => setHover(n.id)} onBlur={() => setHover(null)}>
                <rect width={W} height={H} rx="7" fill={chain ? '#1e1b4b' : '#070B14'} strokeWidth={chain ? 2 : 1.25}
                  stroke={chain ? '#A78BFA' : ai ? '#8B5CF6' : color} strokeDasharray={ai ? '5 3' : undefined} />
                <text x="11" y="16" fill={chain ? '#C4B5FD' : '#94A3B8'} fontSize="9.5" fontWeight="600">{TYPE[n.type].toUpperCase()}</text>
                {lines.map((line, i) => <text key={i} x="11" y={lines.length > 1 ? 32 + i * 15 : 38} fill="#F1F5F9" fontSize="12">{line}</text>)}
                <title>{chain ? n.label : `${n.label} (${status})`}</title>
              </g>
            )
          })}
        </svg>
      </div>
      <details className="mt-2 text-xs text-slate-400">
        <summary className="cursor-pointer">Relationships ({shown.length})</summary>
        <ul className="mt-2 space-y-1">
          {shown.map((e, i) => <li key={i}>{byId[e.source].label} <span style={{ color: EDGE[e.relation]?.[0] || '#94A3B8' }}>{e.relation === 'MATCHES' ? 'DOMAIN MATCH' : e.relation}</span> {byId[e.target].label}</li>)}
        </ul>
      </details>
    </div>
  )
}
