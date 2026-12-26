import { useState } from 'react'

const COLUMN = { Company: 0, Message: 1, Recruiter: 1, EmailDomain: 2, ApplicationURL: 2, MessageIndicator: 3, Correlation: 4 }
const COLOR = { flagged: '#EF4444', verified: '#10B981', unverified: '#64748B', unavailable: '#64748B' }
const EDGE = { MISMATCHES: '#EF4444', CORROBORATES: '#8B5CF6', TRIGGERS: '#F59E0B', MATCHES: '#10B981' }
const W = 168, H = 46, GX = 56, GY = 18
const clip = (s) => (s.length > 25 ? s.slice(0, 24) + '…' : s)

export default function EvidenceGraph({ nodes, edges }) {
  const [active, setActive] = useState(null)
  const columns = [0, 1, 2, 3, 4].map((c) => nodes.filter((n) => COLUMN[n.type] === c)).filter((c) => c.length)
  const height = Math.max(...columns.map((c) => c.length)) * (H + GY) + GY
  const width = columns.length * (W + GX) - GX + 4
  const pos = {}
  columns.forEach((col, x) => col.forEach((n, y) => {
    pos[n.id] = { x: 2 + x * (W + GX), y: (height - col.length * (H + GY) + GY) / 2 + y * (H + GY) }
  }))
  const label = Object.fromEntries(nodes.map((n) => [n.id, n.label]))
  const shown = active ? edges.filter((e) => e.source === active || e.target === active) : edges

  return (
    <div>
      <div className="overflow-x-auto">
        <svg width="100%" style={{ maxWidth: width, minWidth: Math.min(width, 760) }} viewBox={`0 0 ${width} ${height}`} role="img" aria-label="Evidence correlation graph">
          {edges.map((e, i) => {
            const a = pos[e.source], b = pos[e.target]
            const forward = a.x < b.x
            const x1 = a.x + (forward ? W : 0), x2 = b.x + (forward ? 0 : W), y1 = a.y + H / 2, y2 = b.y + H / 2
            const on = !active || e.source === active || e.target === active
            return (
              <path key={i} d={`M${x1},${y1} C${(x1 + x2) / 2},${y1} ${(x1 + x2) / 2},${y2} ${x2},${y2}`} fill="none"
                stroke={EDGE[e.relation] || '#475569'} strokeWidth="1.5" strokeDasharray={e.relation === 'UNVERIFIED' ? '4 4' : undefined} opacity={on ? 0.8 : 0.1}>
                <title>{`${label[e.source]} ${e.relation} ${label[e.target]}`}</title>
              </path>
            )
          })}
          {nodes.map((n) => (
            <g key={n.id} transform={`translate(${pos[n.id].x},${pos[n.id].y})`} tabIndex="0" className="cursor-pointer"
              onMouseEnter={() => setActive(n.id)} onMouseLeave={() => setActive(null)} onFocus={() => setActive(n.id)} onBlur={() => setActive(null)}>
              <rect width={W} height={H} rx="6" fill={n.type === 'Correlation' ? '#1e1b4b' : '#070B14'}
                stroke={n.type === 'Correlation' ? '#8B5CF6' : COLOR[n.verification_status]} strokeDasharray={n.evidence_type === 'ai_interpretation' ? '5 3' : undefined} />
              <text x="10" y="18" fill="#64748B" fontSize="9">{n.type.toUpperCase()}</text>
              <text x="10" y="34" fill="#E2E8F0" fontSize="11">{clip(n.label)}</text>
              <title>{`${n.label} (${n.verification_status})`}</title>
            </g>
          ))}
        </svg>
      </div>
      <details className="mt-2 text-xs text-slate-400">
        <summary className="cursor-pointer">Relationships ({shown.length})</summary>
        <ul className="mt-2 space-y-1">
          {shown.map((e, i) => <li key={i}>{label[e.source]} <span style={{ color: EDGE[e.relation] || '#94A3B8' }}>{e.relation}</span> {label[e.target]}</li>)}
        </ul>
      </details>
    </div>
  )
}
