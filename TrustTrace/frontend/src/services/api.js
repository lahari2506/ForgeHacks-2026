/** @typedef {{id:string, risk_score:number, risk_category:string, confidence:string, summary:string}} Summary */
const BASE = import.meta.env.VITE_API_BASE || '/api'

async function request(path, options = {}) {
  let response
  try {
    response = await fetch(BASE + path, { headers: { 'Content-Type': 'application/json' }, ...options })
  } catch {
    throw new Error('Cannot reach the TrustTrace backend. Is it running on port 8000?')
  }
  if (response.status === 204) return null
  const data = await response.json().catch(() => null)
  if (!response.ok || !data) {
    const fields = data?.errors?.map((e) => `${e.field || 'input'}: ${e.message}`).join('; ')
    throw new Error(fields || data?.detail || `Request failed (${response.status}). Is the backend running?`)
  }
  return data
}

export const api = {
  health: () => request('/health'),
  weights: () => request('/settings'),
  samples: () => request('/demo/samples'),
  analyze: (body) => request('/analyze', { method: 'POST', body: JSON.stringify(body) }),
  list: (params = {}) => request('/investigations?' + new URLSearchParams(params)),
  get: (id) => request(`/investigations/${encodeURIComponent(id)}`),
  remove: (id) => request(`/investigations/${encodeURIComponent(id)}`, { method: 'DELETE' }),
  purge: (params) => request('/investigations?' + new URLSearchParams(params), { method: 'DELETE' }),
}
