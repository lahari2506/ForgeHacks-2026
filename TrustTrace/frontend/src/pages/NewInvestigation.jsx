import { Loader2, SearchCheck } from 'lucide-react'
import { useEffect, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { ErrorBox, Title } from '../components/ui.jsx'
import { useApi } from '../hooks/useApi.js'
import { api } from '../services/api.js'

const EMPTY = { input_channel: 'email', message: '', url: '', recruiter_name: '', claimed_company: '', official_domain: '' }
const CHANNELS = [['email', 'Email'], ['linkedin', 'LinkedIn'], ['whatsapp', 'WhatsApp'], ['jd', 'Job description'], ['url', 'URL only']]
const SAMPLE_HINT = { fraud: ['A', 'Fee, urgency, Gmail sender, lookalike link'], legit: ['B', 'Consistent domains, no payment'],
  ambiguous: ['C', 'Too little to judge'] }
const STAGES = ['Redacting sensitive data', 'Analysing message', 'Checking identity and domains', 'Correlating evidence']

export default function NewInvestigation() {
  const [form, setForm] = useState(EMPTY)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [stage, setStage] = useState(0)
  const samples = useApi(api.samples)
  const navigate = useNavigate()
  const [params] = useSearchParams()
  const [selected, setSelected] = useState('')
  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value })

  function load({ id, title, ...rest }) {
    setForm({ ...EMPTY, ...rest }); setSelected(id); setError('')
  }

  useEffect(() => {
    const wanted = samples.data?.find((s) => s.id === params.get('sample'))
    if (wanted) load(wanted)
  }, [samples.data, params])

  useEffect(() => {
    if (!busy) return
    setStage(0)
    const timer = setInterval(() => setStage((s) => Math.min(s + 1, STAGES.length - 1)), 900)
    return () => clearInterval(timer)
  }, [busy])

  async function submit(e) {
    e.preventDefault()
    if (!form.message.trim() && !form.url.trim()) return setError('Paste a message or enter a URL.')
    const domain = form.official_domain.trim()
    if (domain && !/^(https?:\/\/)?[a-z0-9-]+(\.[a-z0-9-]+)+\/?$/i.test(domain)) return setError('Official domain should look like company.com')
    if (/\s/.test(form.url.trim())) return setError('The application URL cannot contain spaces.')
    setError(''); setBusy(true)
    try {
      const body = Object.fromEntries(Object.entries(form).filter(([, v]) => v.trim()))
      const report = await api.analyze(body)
      navigate(`/reports/${report.id}`)
    } catch (err) {
      setError(err.message); setBusy(false)
    }
  }

  const field = (key, label, placeholder, max) => (
    <label className="block text-sm"><span className="text-slate-400">{label}</span>
      <input className="input mt-1" value={form[key]} onChange={set(key)} placeholder={placeholder} maxLength={max} /></label>
  )

  return (
    <>
      <Title sub="Paste an offer or load a demo case. Demo cases run through the same analysis pipeline as your own input.">New Investigation</Title>
      <div className="grid gap-3 sm:grid-cols-3">
        {samples.data?.map((s) => (
          <button key={s.id} type="button" aria-pressed={selected === s.id} onClick={() => load(s)}
            className={`rounded-lg border p-3 text-left transition-colors ${selected === s.id ? 'border-blue-500 bg-blue-600/15' : 'border-line bg-panel hover:border-blue-500'}`}>
            <p className="text-sm font-semibold">Scenario {SAMPLE_HINT[s.id]?.[0]}: {s.title}</p>
            <p className="mt-1 text-xs text-slate-400">{SAMPLE_HINT[s.id]?.[1]}</p>
          </button>
        ))}
      </div>
      <ErrorBox message={samples.error || error} />
      <form onSubmit={submit} className="card space-y-4">
        <div className="flex flex-wrap gap-2" role="radiogroup" aria-label="Channel">
          {CHANNELS.map(([value, label]) => (
            <button type="button" role="radio" aria-checked={form.input_channel === value} key={value}
              className={`btn ${form.input_channel === value ? 'border-blue-500 bg-blue-600/15' : ''}`} onClick={() => setForm({ ...form, input_channel: value })}>{label}</button>
          ))}
        </div>
        <label className="block text-sm"><span className="text-slate-400">Message, offer or job description</span>
          <textarea className="input mt-1 min-h-[220px] font-mono" value={form.message} onChange={set('message')} maxLength={20000} placeholder="Paste the full message, including the sender address" />
          <span className="text-xs text-slate-500">{form.message.length} / 20000 · Sensitive numbers are redacted before storage.</span></label>
        {field('url', 'Application URL', 'https://…', 2048)}
        <div className="grid gap-4 md:grid-cols-3">
          {field('recruiter_name', 'Recruiter name (optional)', '', 200)}
          {field('claimed_company', 'Claimed company (optional)', '', 200)}
          {field('official_domain', 'Official domain (optional)', 'company.com (from a source you trust)', 253)}
        </div>
        <div className="flex flex-wrap items-center gap-3">
          <button className="btn-primary" disabled={busy}>{busy ? <Loader2 size={16} className="animate-spin" /> : <SearchCheck size={16} />} Analyze</button>
          {busy && <span className="text-sm text-slate-400" role="status">{STAGES[stage]}…</span>}
        </div>
      </form>
    </>
  )
}
