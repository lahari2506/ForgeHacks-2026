import { Loader2, SearchCheck } from 'lucide-react'
import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { ErrorBox, Title } from '../components/ui.jsx'
import { useApi } from '../hooks/useApi.js'
import { api } from '../services/api.js'

const COMMON = ['message', 'url', 'recruiter_name', 'claimed_company', 'official_domain']
// Must match CHANNEL_FIELDS in backend/app/schemas
const EXTRA = { email: ['sender_email', 'subject'], linkedin: ['profile_url', 'profile_info', 'job_post'], whatsapp: ['phone_number'] }
const fieldsFor = (channel) => [...COMMON, ...(EXTRA[channel] || [])]
const emptyDraft = (channel) => Object.fromEntries(fieldsFor(channel).map((k) => [k, '']))
const CHANNELS = [['email', 'Email'], ['linkedin', 'LinkedIn'], ['whatsapp', 'WhatsApp'], ['jd', 'Job description'], ['url', 'URL only']]
const MESSAGE_LABEL = { email: 'Email message', linkedin: 'Recruiter message', whatsapp: 'WhatsApp message' }
const STAGES = ['Redacting sensitive data', 'Analysing message', 'Checking identity and domains', 'Correlating evidence']

export default function NewInvestigation() {
  const [channel, setChannel] = useState('email')
  // One draft per channel, so content typed for one channel is never submitted as another.
  const [drafts, setDrafts] = useState({})
  const form = drafts[channel] || emptyDraft(channel)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [stage, setStage] = useState(0)
  const samples = useApi(api.samples)
  const navigate = useNavigate()
  const set = (key) => (e) => {
    const { value } = e.target
    setDrafts((d) => ({ ...d, [channel]: { ...(d[channel] || emptyDraft(channel)), [key]: value } }))
  }

  useEffect(() => {
    if (!busy) return
    setStage(0)
    const timer = setInterval(() => setStage((s) => Math.min(s + 1, STAGES.length - 1)), 900)
    return () => clearInterval(timer)
  }, [busy])

  async function submit(e) {
    e.preventDefault()
    if (!['message', 'url', 'job_post', 'profile_info'].some((k) => form[k]?.trim())) return setError('Paste a message or enter a URL.')
    setError(''); setBusy(true)
    try {
      const body = { input_channel: channel, ...Object.fromEntries(Object.entries(form).filter(([, v]) => v.trim())) }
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

  const area = (key, label, placeholder, rows = 'min-h-[110px]') => (
    <label className="block text-sm"><span className="text-slate-400">{label}</span>
      <textarea className={`input mt-1 ${rows} font-mono`} value={form[key]} onChange={set(key)} maxLength={20000} placeholder={placeholder} /></label>
  )

  return (
    <>
      <Title>New Investigation</Title>
      <div className="flex flex-wrap gap-2">
        {samples.data?.map((s) => (
          <button key={s.id} type="button" className="btn" onClick={() => {
            const { id, title, input_channel, ...rest } = s
            setChannel(input_channel); setDrafts((d) => ({ ...d, [input_channel]: { ...emptyDraft(input_channel), ...rest } })); setError('')
          }}>
            Load sample: {s.title}
          </button>
        ))}
      </div>
      <ErrorBox message={samples.error || error} />
      <form onSubmit={submit} className="card space-y-4">
        <div className="flex flex-wrap gap-2" role="radiogroup" aria-label="Channel">
          {CHANNELS.map(([value, label]) => (
            <button type="button" role="radio" aria-checked={channel === value} key={value}
              className={`btn ${channel === value ? 'border-blue-500 bg-blue-600/15' : ''}`} onClick={() => { setChannel(value); setError('') }}>{label}</button>
          ))}
        </div>
        {channel === 'email' && <>
          <div className="grid gap-4 md:grid-cols-2">
            {field('sender_email', 'Sender email (optional)', 'name@company.com', 254)}
            {field('subject', 'Subject (optional)', '', 300)}
          </div>
          <p className="text-xs text-slate-500">Attachments are not supported; they are not uploaded or scanned.</p>
        </>}
        {channel === 'linkedin' && <>
          {field('profile_url', 'Recruiter profile URL (optional)', 'https://www.linkedin.com/in/…', 2048)}
          {area('profile_info', 'Profile information (optional)', 'Headline, stated employer, about text, as shown on the profile')}
          {area('job_post', 'Job post (optional)', 'Paste the job post')}
        </>}
        {channel === 'whatsapp' && field('phone_number', 'Sender phone number (optional)', '+91 …, include the country code', 25)}
        <label className="block text-sm"><span className="text-slate-400">{MESSAGE_LABEL[channel] || 'Message, offer or job description'}</span>
          <textarea className="input mt-1 min-h-[220px] font-mono" value={form.message} onChange={set('message')} maxLength={20000}
            placeholder={channel === 'email' ? 'Paste the email body (From: and Subject: lines are read if present)' : 'Paste the full message'} />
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
