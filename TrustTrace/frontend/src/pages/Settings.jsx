import { useState } from 'react'
import { Chip, ErrorBox, Loading, Title } from '../components/ui.jsx'
import { useApi } from '../hooks/useApi.js'
import { api } from '../services/api.js'

const NAMES = { llm: 'LLM provider', google_safe_browsing: 'Google Safe Browsing', urlhaus: 'URLhaus', rdap: 'RDAP', dns: 'DNS', tls: 'TLS inspection' }

export default function Settings() {
  const health = useApi(api.health)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')

  async function purge(params, question) {
    if (!window.confirm(question)) return
    try { const r = await api.purge(params); setMessage(`Deleted ${r.deleted} investigation(s).`); setError('') } catch (e) { setError(e.message) }
  }

  return (
    <>
      <Title sub="Integration status, privacy and data retention.">Settings</Title>
      <ErrorBox message={health.error || error} />
      <section className="card">
        <h2 className="card-title">Integrations</h2>
        {health.loading && <Loading />}
        {health.data && Object.entries(health.data.integrations).map(([key, value]) => {
          const status = typeof value === 'string' ? value : value.status
          return <div key={key} className="flex justify-between border-t border-line py-2 text-sm first:border-0"><span>{NAMES[key]}{value.provider ? ` (${value.provider})` : ''}</span><Chip value={status} /></div>
        })}
        <p className="mt-2 text-xs text-slate-500">"Configured" or "enabled" does not mean the service has been tested. Disabled checks are SKIPPED and reports show them as UNAVAILABLE. Keys are set in the .env file and are never sent to the browser.</p>
      </section>
      <section className="card">
        <h2 className="card-title">Privacy and redaction</h2>
        <ul className="list-disc space-y-1 pl-5 text-sm text-slate-300">
          <li>Aadhaar-like numbers, PAN, SSN, bank accounts, IFSC codes, card numbers, passwords, OTPs and PINs are redacted before storage or any LLM call.</li>
          <li>Redaction is pattern-based and can miss unusual formats. Names, emails and phone numbers are kept as investigation evidence.</li>
          <li>With network checks enabled, domains are sent to DNS and RDAP, and URLs to any configured reputation service.</li>
          <li>With an LLM configured, the redacted message is sent to that provider.</li>
        </ul>
      </section>
      <section className="card">
        <h2 className="card-title">Data retention</h2>
        <p className="mb-3 text-sm text-slate-400">Investigations are kept until you delete them. Deleted demo cases are recreated at the next backend start while demo seeding is on.</p>
        <div className="flex flex-wrap gap-2">
          <button className="btn" onClick={() => purge({ older_than_days: 30 }, 'Delete investigations older than 30 days?')}>Delete older than 30 days</button>
          <button className="btn border-red-500/50 text-red-300" onClick={() => purge({ all: true }, 'Delete ALL investigations? This cannot be undone.')}>Delete all investigations</button>
        </div>
        {message && <p role="status" className="mt-2 text-sm text-emerald-400">{message}</p>}
      </section>
    </>
  )
}
