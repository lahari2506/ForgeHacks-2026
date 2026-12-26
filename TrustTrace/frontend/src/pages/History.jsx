import { useState } from 'react'
import { Link } from 'react-router-dom'
import InvestigationTable from '../components/InvestigationTable.jsx'
import { Empty, ErrorBox, Loading, RISK, Title } from '../components/ui.jsx'
import { useApi } from '../hooks/useApi.js'
import { api } from '../services/api.js'

export default function History() {
  const [q, setQ] = useState('')
  const [category, setCategory] = useState('')
  const [page, setPage] = useState(1)
  const [actionError, setActionError] = useState('')
  const { data, error, loading, reload } = useApi(() => api.list({ q, category, page }), [q, category, page])

  async function remove(id) {
    if (!window.confirm('Delete this investigation permanently?')) return
    try { await api.remove(id); setActionError(''); reload() } catch (e) { setActionError(e.message) }
  }

  const pages = data ? Math.max(1, Math.ceil(data.total / data.page_size)) : 1
  return (
    <>
      <Title sub="Stored on this machine with sensitive numbers redacted.">History</Title>
      <div className="flex flex-wrap gap-2">
        <input className="input max-w-xs" placeholder="Search company or summary" value={q} maxLength={100} onChange={(e) => { setQ(e.target.value); setPage(1) }} />
        <select className="input max-w-[220px]" aria-label="Risk filter" value={category} onChange={(e) => { setCategory(e.target.value); setPage(1) }}>
          <option value="">All risk levels</option>{Object.keys(RISK).map((k) => <option key={k}>{k}</option>)}
        </select>
      </div>
      <ErrorBox message={error || actionError} />
      <section className="card">{!data ? loading && <Loading /> : data.items.length ? <InvestigationTable items={data.items} onDelete={remove} />
          : q || category ? <Empty title="Nothing matches these filters"><button className="btn" onClick={() => { setQ(''); setCategory(''); setPage(1) }}>Clear filters</button></Empty>
          : <Empty title="No investigations yet"><Link className="btn-primary" to="/investigate">New Investigation</Link></Empty>}</section>
      <div className="flex items-center gap-3 text-sm text-slate-400">
        <button className="btn" disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</button>Page {page} of {pages}
        <button className="btn" disabled={page >= pages} onClick={() => setPage(page + 1)}>Next</button>
      </div>
    </>
  )
}
