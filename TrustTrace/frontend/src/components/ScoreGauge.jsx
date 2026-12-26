export default function ScoreGauge({ score, color, inconclusive }) {
  const c = 2 * Math.PI * 42
  return (
    <svg viewBox="0 0 100 100" className="h-28 w-28 shrink-0" role="img" aria-label={inconclusive ? 'No risk score: inconclusive' : `Risk score ${score} of 100`}>
      <circle cx="50" cy="50" r="42" fill="none" stroke="#1E293B" strokeWidth="8" />
      <circle cx="50" cy="50" r="42" fill="none" stroke={color} strokeWidth="8" strokeDasharray={`${inconclusive ? 0 : (score / 100) * c} ${c}`} transform="rotate(-90 50 50)" />
      <text x="50" y="52" textAnchor="middle" fill="#F1F5F9" fontSize="24" fontWeight="700">{inconclusive ? '—' : score}</text>
      <text x="50" y="66" textAnchor="middle" fill="#64748B" fontSize="9">{inconclusive ? 'no score' : '/ 100'}</text>
    </svg>
  )
}
