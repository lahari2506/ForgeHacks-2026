import { Trash2 } from 'lucide-react'
import { Link } from 'react-router-dom'
import { RiskBadge, when } from './ui.jsx'

export default function InvestigationTable({ items, onDelete }) {
  if (!items.length) return <p className="text-sm text-slate-400">No investigations found.</p>
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[640px]">
        <thead><tr><th className="th">Date</th><th className="th">Company</th><th className="th">Risk</th><th className="th">Summary</th><th className="th" /></tr></thead>
        <tbody>
          {items.map((i) => (
            <tr key={i.id} className="hover:bg-line/40">
              <td className="td whitespace-nowrap text-slate-400">{when(i.created_at)}</td>
              <td className="td">{i.claimed_company || <span className="text-slate-500">Unknown</span>}{i.is_demo && <span className="ml-2 text-xs text-violet-400">demo</span>}</td>
              <td className="td"><RiskBadge category={i.risk_category} /></td>
              <td className="td max-w-sm text-slate-400"><div className="line-clamp-2">{i.summary}</div></td>
              <td className="td whitespace-nowrap text-right">
                <Link className="btn" to={`/reports/${i.id}`}>Open report</Link>
                {onDelete && <button className="btn ml-2" aria-label="Delete" onClick={() => onDelete(i.id)}><Trash2 size={14} /></button>}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
