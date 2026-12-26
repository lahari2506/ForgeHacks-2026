import { Plus } from 'lucide-react'
import { Link } from 'react-router-dom'
import { Bar, BarChart, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import InvestigationTable from '../components/InvestigationTable.jsx'
import { ErrorBox, Loading, RISK, Title } from '../components/ui.jsx'
import { useApi } from '../hooks/useApi.js'
import { api } from '../services/api.js'

export default function Dashboard() {
  const { data, error, loading } = useApi(() => api.list({ page_size: 1 }))
  const cta = <Link to="/investigate" className="btn-primary"><Plus size={16} /> New Investigation</Link>
  if (loading) return <Loading />
  if (error) return <><Title action={cta}>Dashboard</Title><ErrorBox message={error} /></>
  const m = data.metrics
  const chart = [['Low', m.low, 'LOW CONCERN'], ['Moderate', m.moderate, 'MODERATE CONCERN'], ['High', m.high, 'HIGH CONCERN'],
    ['Critical', m.critical, 'CRITICAL CONCERN'], ['Inconclusive', m.inconclusive, 'INCONCLUSIVE']].map(([name, value, k]) => ({ name, value, fill: RISK[k] }))
  return (
    <>
      <Title action={cta}>Dashboard</Title>
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        {[['Total investigations', m.total, '#3B82F6'], ['Critical / High', m.critical + m.high, '#EF4444'],
          ['Moderate', m.moderate, '#F59E0B'], ['Low / Inconclusive', m.low + m.inconclusive, '#10B981']].map(([label, value, color]) => (
          <div key={label} className="card border-t-2" style={{ borderTopColor: color }}>
            <p className="text-xs uppercase text-slate-400">{label}</p><p className="mt-1 text-3xl font-semibold">{value}</p>
          </div>
        ))}
      </div>
      <section className="card">
        <h2 className="card-title">Risk distribution</h2>
        <ResponsiveContainer width="100%" height={220}>
          <BarChart data={chart} margin={{ left: -20 }}>
            <XAxis dataKey="name" stroke="#64748B" fontSize={12} /><YAxis allowDecimals={false} stroke="#64748B" fontSize={12} />
            <Tooltip cursor={{ fill: '#1E293B' }} contentStyle={{ background: '#070B14', border: '1px solid #1E293B' }} />
            <Bar dataKey="value" name="Cases">{chart.map((c) => <Cell key={c.name} fill={c.fill} />)}</Bar>
          </BarChart>
        </ResponsiveContainer>
      </section>
      <section className="card"><h2 className="card-title">Recent investigations</h2><InvestigationTable items={data.recent} /></section>
    </>
  )
}
