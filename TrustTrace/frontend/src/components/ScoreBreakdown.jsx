const signed = (n) => (n > 0 ? `+${n}` : String(n))

export default function ScoreBreakdown({ rows, math, inconclusive, note }) {
  const totals = [
    ['Indicator weights after adjustment', math.indicator_adjusted_total],
    ['Group cap reduction', signed(-math.group_cap_reduction)],
    ['Correlation synergy', signed(math.synergy_total)],
    ...(math.floor_adjustment ? [['Known-malicious floor', signed(math.floor_adjustment)]] : []),
    ['Pre-cap subtotal', math.pre_cap_subtotal],
    ['Cap at 100', signed(math.cap_adjustment)],
    ...(math.rounding_adjustment ? [['Rounding', signed(math.rounding_adjustment)]] : []),
  ]
  return (
    <div>
      <p className="mb-3 text-xs text-amber-300">{note}</p>
      {rows.length > 0 && (
        <div className="overflow-x-auto">
          <table className="w-full min-w-[620px]">
            <thead><tr><th className="th">Signal</th><th className="th text-right">Base</th><th className="th text-right">Adjusted</th><th className="th text-right">Applied</th><th className="th">Why it changed</th></tr></thead>
            <tbody>
              {rows.map((b, i) => (
                <tr key={i} className={b.type === 'synergy' ? 'bg-violet-500/10' : ''}>
                  <td className="td">{b.indicator}</td><td className="td text-right tabular-nums">{b.base_weight}</td>
                  <td className="td text-right tabular-nums">{b.adjusted_weight ?? '–'}</td>
                  <td className="td text-right font-medium tabular-nums">{b.applied}</td><td className="td text-slate-400">{b.note}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <dl className="ml-auto mt-3 max-w-sm space-y-1 text-sm tabular-nums">
        {totals.map(([k, v]) => <div key={k} className="flex justify-between gap-4"><dt className="text-slate-400">{k}</dt><dd>{v}</dd></div>)}
        <div className="flex justify-between gap-4 border-t border-line pt-2 text-base font-semibold">
          <dt>Final score</dt><dd>{inconclusive ? 'Not reported (inconclusive)' : `${math.final_score} / 100`}</dd>
        </div>
      </dl>
    </div>
  )
}
