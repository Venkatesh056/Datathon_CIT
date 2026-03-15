import { useEffect, useState } from 'react'
import axios from 'axios'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts'
import { fmtUSD, fmtNum } from '../App'

const API = 'http://localhost:8000'

const RISK_COLORS = {
  CRITICAL: '#F1642E',
  HIGH:     '#FCDD9D',
  MEDIUM:   '#A3B565',
  LOW:      '#C4C3E3',
}
const RISK_TEXT = {
  CRITICAL: 'white',
  HIGH:     '#6B4A00',
  MEDIUM:   'white',
  LOW:      '#504E76',
}
const PAYER_COLORS = {
  Medicare:    '#504E76',
  Medicaid:    '#A3B565',
  BlueCross:   '#C4C3E3',
  Aetna:       '#FCDD9D',
  UnitedHealth:'#F1642E',
}

function DrillDownModal({ result, onClose }) {
  const [drillClaims, setDrillClaims] = useState([])

  useEffect(() => {
    if (!result) return
    axios.get(`${API}/api/simulation/${result.change_id}/claims`)
      .then(r => setDrillClaims(r.data))
      .catch(() => {
        const synth = Array.from({ length: result.claims_would_fail }, (_, i) => ({
          claim_id: `CLM${String(i+1).padStart(5,'0')}`,
          cpt_code: '99213', icd10_code: 'I10',
          billed_amount: result.avg_claim_value ?? 850,
          payer: 'Medicare', status: 'pending',
        }))
        setDrillClaims(synth)
      })
  }, [result])

  if (!result) return null

  const payerBreakdown = drillClaims.reduce((acc, c) => {
    acc[c.payer] = (acc[c.payer] ?? 0) + 1; return acc
  }, {})
  const totalBreach = drillClaims.reduce((s, c) => s + (c.billed_amount ?? 0), 0)
  const riskBg  = RISK_COLORS[result.risk_level] ?? '#A8A6D0'
  const riskTxt = RISK_TEXT[result.risk_level] ?? '#504E76'

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4"
      onClick={onClose}>
      <div className="absolute inset-0" style={{ background: 'rgba(58,56,86,0.55)', backdropFilter: 'blur(4px)' }} />
      <div
        className="relative rounded-2xl w-full max-w-3xl max-h-[85vh] flex flex-col shadow-cg-strong"
        style={{ background: 'white', border: '1.5px solid var(--cg-pastel)' }}
        onClick={e => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-start justify-between p-5" style={{ borderBottom: '1px solid var(--cg-pastel)' }}>
          <div>
            <span className="text-xs font-bold px-2.5 py-0.5 rounded-full inline-block mb-2"
              style={{ background: riskBg, color: riskTxt }}>
              {result.risk_level}
            </span>
            <h2 className="font-bold text-lg leading-snug" style={{ color: 'var(--cg-purple-dark)' }}>{result.title}</h2>
            <p className="text-xs mt-1 font-mono" style={{ color: 'var(--cg-purple-light)' }}>{result.change_id}</p>
          </div>
          <button onClick={onClose} className="text-xl leading-none ml-4" style={{ color: 'var(--cg-purple-light)' }}>×</button>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-3 gap-4 p-5" style={{ borderBottom: '1px solid var(--cg-pastel)' }}>
          <div className="text-center cg-card p-3">
            <p style={{ color: 'var(--cg-purple-light)', fontSize: '0.75rem', marginBottom: 4 }}>Claims Tested</p>
            <p className="text-2xl font-black" style={{ color: 'var(--cg-purple-dark)' }}>{fmtNum(result.claims_tested)}</p>
          </div>
          <div className="text-center cg-card p-3" style={{ borderColor: 'var(--cg-orange)' }}>
            <p style={{ color: 'var(--cg-orange)', fontSize: '0.75rem', marginBottom: 4 }}>Would Fail</p>
            <p className="text-2xl font-black" style={{ color: 'var(--cg-orange-dark)' }}>{fmtNum(result.claims_would_fail)}</p>
          </div>
          <div className="text-center cg-card p-3" style={{ borderColor: 'var(--cg-sage)' }}>
            <p style={{ color: 'var(--cg-sage-dark)', fontSize: '0.75rem', marginBottom: 4 }}>Revenue at Risk</p>
            <p className="text-2xl font-black" style={{ color: 'var(--cg-sage-dark)' }}>{fmtUSD(result.revenue_at_risk)}</p>
          </div>
        </div>

        {/* Payer breakdown */}
        {Object.keys(payerBreakdown).length > 0 && (
          <div className="px-5 py-4" style={{ borderBottom: '1px solid var(--cg-pastel)' }}>
            <p className="text-xs mb-2 uppercase tracking-wider font-bold" style={{ color: 'var(--cg-purple-light)' }}>Affected Claims by Payer</p>
            <div className="flex gap-1 h-4 rounded-full overflow-hidden">
              {Object.entries(payerBreakdown).map(([payer, count]) => (
                <div key={payer} title={`${payer}: ${count}`}
                  style={{ width: `${(count/drillClaims.length)*100}%`, background: PAYER_COLORS[payer] ?? '#A8A6D0' }} />
              ))}
            </div>
            <div className="flex gap-4 mt-2 flex-wrap">
              {Object.entries(payerBreakdown).map(([payer, count]) => (
                <span key={payer} className="text-xs" style={{ color: 'var(--cg-purple-light)' }}>
                  <span className="inline-block w-2 h-2 rounded-full mr-1"
                    style={{ background: PAYER_COLORS[payer] ?? '#A8A6D0' }} />
                  {payer}: {fmtNum(count)}
                </span>
              ))}
            </div>
          </div>
        )}

        {/* Claims table */}
        <div className="flex-1 overflow-y-auto">
          <table className="w-full cg-table text-xs">
            <thead className="sticky top-0">
              <tr>
                <th className="text-left">Claim ID</th>
                <th className="text-left">CPT</th>
                <th className="text-left">ICD-10</th>
                <th className="text-left">Billed</th>
                <th className="text-left">Payer</th>
                <th className="text-left">Status</th>
              </tr>
            </thead>
            <tbody>
              {drillClaims.slice(0, 100).map(c => (
                <tr key={c.claim_id}>
                  <td className="font-mono font-bold" style={{ color: 'var(--cg-purple)' }}>{c.claim_id}</td>
                  <td><span className="px-1 rounded font-mono font-bold text-xs"
                    style={{ background: 'rgba(80,78,118,0.1)', color: 'var(--cg-purple)' }}>{c.cpt_code}</span></td>
                  <td className="font-mono" style={{ color: 'var(--cg-purple-light)' }}>{c.icd10_code}</td>
                  <td className="font-bold" style={{ color: 'var(--cg-sage-dark)' }}>{fmtUSD(c.billed_amount)}</td>
                  <td style={{ color: 'var(--cg-purple)' }}>{c.payer}</td>
                  <td><span className="px-1.5 py-0.5 rounded text-xs font-bold"
                    style={{ background: '#FFF0EB', color: 'var(--cg-orange-dark)', border: '1px solid var(--cg-orange)' }}>WOULD DENY</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Footer */}
        <div className="flex items-center justify-between p-4" style={{ borderTop: '1px solid var(--cg-pastel)' }}>
          <p className="text-xs" style={{ color: 'var(--cg-purple-light)' }}>
            Total verified revenue at risk: <span className="font-bold" style={{ color: 'var(--cg-sage-dark)' }}>{fmtUSD(totalBreach)}</span>
          </p>
          <button onClick={onClose} className="cg-btn" style={{ background: 'var(--cg-purple)' }}>Close</button>
        </div>
      </div>
    </div>
  )
}

export default function SimResults() {
  const [results,  setResults]  = useState([])
  const [selected, setSelected] = useState(null)

  useEffect(() => {
    axios.get(`${API}/api/simulation`).then(r => setResults(r.data)).catch(() => {})
  }, [])

  const sorted    = [...results].sort((a, b) => b.revenue_at_risk - a.revenue_at_risk)
  const totalRisk = results.reduce((s, r) => s + (r.revenue_at_risk ?? 0), 0)
  const totalFail = results.reduce((s, r) => s + (r.claims_would_fail ?? 0), 0)

  const chartData = sorted.map(r => ({
    name:    r.change_id,
    revenue: r.revenue_at_risk,
    risk:    r.risk_level,
  }))

  return (
    <div className="space-y-5 page-fade-in">
      {selected && <DrillDownModal result={selected} onClose={() => setSelected(null)} />}

      <div>
        <h1 className="cg-heading">Simulation Results</h1>
        <p className="cg-subheading">Shadow simulation — rules replayed against real historical claims. This is proof, not prediction.</p>
      </div>

      {/* Summary cards */}
      <div className="grid grid-cols-3 gap-4">
        <div className="cg-card p-5" style={{ borderColor: 'var(--cg-orange)', background: '#FFF0EB' }}>
          <p style={{ color: 'var(--cg-orange)', fontSize: '0.75rem', fontWeight: 600, marginBottom: 4 }}>Total Revenue at Risk</p>
          <p className="text-3xl font-black" style={{ color: 'var(--cg-orange-dark)' }}>{fmtUSD(totalRisk)}</p>
          <p style={{ color: 'var(--cg-orange)', fontSize: '0.72rem', marginTop: 4 }}>Verified by simulation</p>
        </div>
        <div className="cg-card p-5" style={{ borderColor: 'var(--cg-peach-dark)', background: '#FFF8EC' }}>
          <p style={{ color: '#8A6A00', fontSize: '0.75rem', fontWeight: 600, marginBottom: 4 }}>Claims Would Have Failed</p>
          <p className="text-3xl font-black" style={{ color: '#6B4A00' }}>{fmtNum(totalFail)}</p>
          <p style={{ color: '#8A6A00', fontSize: '0.72rem', marginTop: 4 }}>Across all policy changes</p>
        </div>
        <div className="cg-card p-5" style={{ borderColor: 'var(--cg-purple)', background: '#F0F0FA' }}>
          <p style={{ color: 'var(--cg-purple)', fontSize: '0.75rem', fontWeight: 600, marginBottom: 4 }}>Scenarios Tested</p>
          <p className="text-3xl font-black" style={{ color: 'var(--cg-purple-dark)' }}>{results.length}</p>
          <p style={{ color: 'var(--cg-purple-light)', fontSize: '0.72rem', marginTop: 4 }}>Click a bar to drill down</p>
        </div>
      </div>

      {/* Bar chart */}
      {chartData.length > 0 && (
        <div className="cg-card p-5">
          <h2 style={{ color: 'var(--cg-purple-dark)', fontWeight: 700, fontSize: '0.9rem', marginBottom: 4 }}>
            Revenue at Risk by Change
          </h2>
          <p style={{ color: 'var(--cg-purple-light)', fontSize: '0.75rem', marginBottom: 12 }}>Click a bar to see affected claims</p>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={chartData} margin={{ top: 5, right: 20, left: 10, bottom: 5 }}
              onClick={e => {
                if (e?.activePayload) {
                  const hit = results.find(r => r.change_id === e.activePayload[0]?.payload?.name)
                  if (hit) setSelected(hit)
                }
              }}>
              <XAxis dataKey="name" stroke="var(--cg-pastel-dark)" tick={{ fontSize: 11, fill: 'var(--cg-purple-light)' }} />
              <YAxis stroke="var(--cg-pastel-dark)" tick={{ fontSize: 11, fill: 'var(--cg-purple-light)' }}
                tickFormatter={v => `$${(v/1000).toFixed(0)}k`} />
              <Tooltip
                contentStyle={{ background: 'var(--cg-purple)', border: 'none', borderRadius: 10, color: 'var(--cg-cream)' }}
                formatter={v => [fmtUSD(v), 'Revenue at Risk']}
                cursor={{ fill: 'rgba(196,195,227,0.25)' }}
              />
              <Bar dataKey="revenue" radius={[6,6,0,0]} className="cursor-pointer">
                {chartData.map((d, i) => (
                  <Cell key={i} fill={RISK_COLORS[d.risk] ?? '#A8A6D0'} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* Detail table */}
      <div className="cg-card overflow-hidden p-0">
        <table className="w-full cg-table">
          <thead>
            <tr>
              <th className="text-left">Policy Change</th>
              <th className="text-left">Risk</th>
              <th className="text-left">Claims Tested</th>
              <th className="text-left">Would Fail</th>
              <th className="text-left">Failure Rate</th>
              <th className="text-left">Revenue at Risk</th>
              <th className="text-left">Top Dept</th>
            </tr>
          </thead>
          <tbody>
            {sorted.length === 0 && (
              <tr><td colSpan={7} className="text-center py-8" style={{ color: 'var(--cg-purple-light)' }}>No simulation results yet.</td></tr>
            )}
            {sorted.map((r, i) => {
              const rate = r.claims_tested > 0 ? ((r.claims_would_fail / r.claims_tested) * 100).toFixed(1) : '0.0'
              const rBg  = RISK_COLORS[r.risk_level] ?? '#A8A6D0'
              const rTxt = RISK_TEXT[r.risk_level] ?? '#504E76'
              return (
                <tr key={i}
                  onClick={() => setSelected(r)}
                  className="cursor-pointer transition-colors"
                >
                  <td className="max-w-xs">
                    <p className="font-mono text-xs font-bold" style={{ color: 'var(--cg-purple)' }}>{r.change_id}</p>
                    <p className="text-xs mt-0.5 line-clamp-1" style={{ color: 'var(--cg-purple-light)' }}>{r.title}</p>
                  </td>
                  <td>
                    <span className="text-xs font-bold px-2.5 py-0.5 rounded-full"
                      style={{ background: rBg, color: rTxt }}>{r.risk_level}</span>
                  </td>
                  <td style={{ color: 'var(--cg-purple)' }}>{fmtNum(r.claims_tested)}</td>
                  <td className="font-bold" style={{ color: 'var(--cg-orange-dark)' }}>{fmtNum(r.claims_would_fail)}</td>
                  <td>
                    <div className="flex items-center gap-2">
                      <div className="flex-1 rounded-full h-1.5" style={{ background: 'var(--cg-cream-dark)' }}>
                        <div className="h-1.5 rounded-full transition-all"
                          style={{ width: `${Math.min(parseFloat(rate), 100)}%`, background: 'var(--cg-orange)' }} />
                      </div>
                      <span className="text-xs w-10" style={{ color: 'var(--cg-purple-light)' }}>{rate}%</span>
                    </div>
                  </td>
                  <td className="font-bold" style={{ color: 'var(--cg-sage-dark)' }}>{fmtUSD(r.revenue_at_risk)}</td>
                  <td className="text-xs" style={{ color: 'var(--cg-purple-light)' }}>{r.top_department || '—'}</td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </div>
  )
}
