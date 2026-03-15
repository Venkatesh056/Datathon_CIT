import { useEffect, useState } from 'react'
import axios from 'axios'
import { fmtUSD, fmtNum } from '../App'

const API = 'http://localhost:8000'

function Toast({ msg, type, onClose }) {
  useEffect(() => { const t = setTimeout(onClose, 3000); return () => clearTimeout(t) }, [])
  return (
    <div
      className="fixed bottom-6 right-24 z-50 px-5 py-3 rounded-xl shadow-cg-strong text-sm font-semibold"
      style={{
        background: type === 'success' ? 'var(--cg-sage)' : 'var(--cg-orange)',
        color: 'white',
        animation: 'pageFade 0.3s ease forwards',
      }}
    >
      {msg}
    </div>
  )
}

export default function ClaimsAtRisk() {
  const [claims,      setClaims]      = useState([])
  const [selected,    setSelected]    = useState(new Set())
  const [releasedIds, setReleasedIds] = useState(new Set())
  const [payerFilter, setPayerFilter] = useState('ALL')
  const [search,      setSearch]      = useState('')
  const [toast,       setToast]       = useState(null)

  useEffect(() => {
    axios.get(`${API}/api/claims/at-risk`).then(r => setClaims(r.data)).catch(() => {})
  }, [])

  const payers   = ['ALL', ...Array.from(new Set(claims.map(c => c.payer))).sort()]
  const visible  = claims.filter(c => !releasedIds.has(c.claim_id))
  const filtered = visible.filter(c => {
    const matchPayer  = payerFilter === 'ALL' || c.payer === payerFilter
    const q           = search.toLowerCase()
    const matchSearch = !q || c.claim_id.toLowerCase().includes(q)
                            || c.cpt_code.toLowerCase().includes(q)
                            || c.icd10_code.toLowerCase().includes(q)
    return matchPayer && matchSearch
  }).slice(0, 100)

  const total    = visible.reduce((s, c) => s + (c.billed_amount ?? 0), 0)
  const selTotal = filtered.filter(c => selected.has(c.claim_id))
                           .reduce((s, c) => s + (c.billed_amount ?? 0), 0)
  const allChecked = filtered.length > 0 && filtered.every(c => selected.has(c.claim_id))

  const toggleAll = () => {
    if (allChecked) setSelected(new Set())
    else setSelected(new Set(filtered.map(c => c.claim_id)))
  }

  const toggleOne = id => {
    const s = new Set(selected)
    s.has(id) ? s.delete(id) : s.add(id)
    setSelected(s)
  }

  const releaseClaims = async ids => {
    const results = await Promise.allSettled(
      ids.map(id => axios.post(`${API}/api/claims/${id}/release`))
    )
    const ok  = results.filter(r => r.status === 'fulfilled').length
    const bad = results.filter(r => r.status === 'rejected').length
    setReleasedIds(prev => new Set([...prev, ...ids]))
    setSelected(new Set())
    if (bad === 0) setToast({ msg: `${ok} claim${ok > 1 ? 's' : ''} released successfully`, type: 'success' })
    else           setToast({ msg: `${ok} released, ${bad} failed`, type: 'error' })
  }

  return (
    <div className="space-y-5 page-fade-in">
      {toast && <Toast {...toast} onClose={() => setToast(null)} />}

      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="cg-heading">Claims at Risk</h1>
          <p className="cg-subheading">Claims currently on compliance hold</p>
        </div>
        <div className="flex gap-4">
          <div className="cg-card px-5 py-3 text-center" style={{ background: '#FFF0EB', borderColor: '#F1642E' }}>
            <p style={{ color: 'var(--cg-orange)', fontSize: '0.75rem', fontWeight: 600 }}>Claims Frozen</p>
            <p style={{ color: 'var(--cg-orange-dark)', fontWeight: 800, fontSize: '1.3rem' }}>{fmtNum(visible.length)}</p>
          </div>
          <div className="cg-card px-5 py-3 text-center" style={{ background: '#FFF8EC', borderColor: '#FCDD9D' }}>
            <p style={{ color: '#8A6A00', fontSize: '0.75rem', fontWeight: 600 }}>Revenue Frozen</p>
            <p style={{ color: '#6B4A00', fontWeight: 800, fontSize: '1.3rem' }}>{fmtUSD(total)}</p>
          </div>
        </div>
      </div>

      {/* Filters */}
      <div className="flex items-center gap-3 flex-wrap">
        <div className="flex gap-1.5 flex-wrap">
          {payers.map(p => (
            <button key={p} onClick={() => setPayerFilter(p)}
              className="cg-chip"
              style={payerFilter === p ? {
                background: 'var(--cg-purple)', borderColor: 'var(--cg-purple)',
                color: 'white', transform: 'translateY(-1px)',
              } : {}}>
              {p}
            </button>
          ))}
        </div>
        <input
          className="cg-input ml-auto w-56"
          placeholder="Search claim, CPT, ICD-10..."
          value={search}
          onChange={e => setSearch(e.target.value)}
        />
      </div>

      {/* Bulk action bar */}
      <div
        className="flex items-center gap-4 px-4 py-3 rounded-xl border-2 transition-all"
        style={{
          background: selected.size > 0 ? '#F0F0FA' : 'rgba(196,195,227,0.15)',
          borderColor: selected.size > 0 ? 'var(--cg-purple)' : 'rgba(196,195,227,0.4)',
        }}
      >
        <span style={{ fontSize: '0.875rem', color: 'var(--cg-purple-light)' }}>
          {selected.size > 0
            ? <><span style={{ color: 'var(--cg-purple-dark)', fontWeight: 700 }}>{fmtNum(selected.size)}</span> selected · {fmtUSD(selTotal)}</>
            : 'Select claims below to bulk release'}
        </span>
        <button
          disabled={selected.size === 0}
          onClick={() => releaseClaims(Array.from(selected))}
          className="cg-btn ml-auto"
          style={selected.size === 0 ? { background: 'var(--cg-pastel-dark)', cursor: 'not-allowed' } : {}}
        >
          Release {selected.size > 0 ? `${selected.size} Selected` : ''}
        </button>
      </div>

      {/* Table */}
      <div className="cg-card overflow-hidden p-0">
        <table className="w-full cg-table">
          <thead>
            <tr>
              <th className="w-8">
                <input type="checkbox" checked={allChecked} onChange={toggleAll}
                  className="rounded" style={{ accentColor: 'var(--cg-orange)' }} />
              </th>
              <th className="text-left">Claim ID</th>
              <th className="text-left">CPT</th>
              <th className="text-left">ICD-10</th>
              <th className="text-left">Billed</th>
              <th className="text-left">Payer</th>
              <th className="text-left">Hold Reason</th>
              <th className="text-left">Applied</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {filtered.length === 0 && (
              <tr><td colSpan={9} className="text-center py-10" style={{ color: 'var(--cg-purple-light)' }}>No claims match filters.</td></tr>
            )}
            {filtered.map(c => (
              <tr key={c.claim_id}
                onClick={() => toggleOne(c.claim_id)}
                className="cursor-pointer transition-colors"
                style={{
                  background: selected.has(c.claim_id) ? 'rgba(196,195,227,0.22)' : undefined,
                }}
              >
                <td onClick={e => e.stopPropagation()}>
                  <input type="checkbox" checked={selected.has(c.claim_id)}
                    onChange={() => toggleOne(c.claim_id)}
                    style={{ accentColor: 'var(--cg-orange)' }} />
                </td>
                <td>
                  <span className="font-mono text-xs font-bold" style={{ color: 'var(--cg-purple)' }}>{c.claim_id}</span>
                </td>
                <td>
                  <span className="text-xs px-1.5 py-0.5 rounded font-bold font-mono"
                    style={{ background: 'rgba(80,78,118,0.12)', color: 'var(--cg-purple)' }}>
                    {c.cpt_code}
                  </span>
                </td>
                <td>
                  <span className="font-mono text-xs" style={{ color: 'var(--cg-purple-light)' }}>{c.icd10_code}</span>
                </td>
                <td>
                  <span className="font-bold text-sm" style={{ color: 'var(--cg-sage-dark)' }}>{fmtUSD(c.billed_amount)}</span>
                </td>
                <td style={{ color: 'var(--cg-purple)', fontWeight: 500 }}>{c.payer}</td>
                <td>
                  <span className="line-clamp-2 text-xs" style={{ color: 'var(--cg-orange-dark)' }}>{c.hold_reason}</span>
                </td>
                <td style={{ color: 'var(--cg-purple-light)', fontSize: '0.75rem' }}>{c.hold_at?.slice(0, 16)}</td>
                <td onClick={e => e.stopPropagation()}>
                  <button
                    onClick={() => releaseClaims([c.claim_id])}
                    className="text-xs px-2.5 py-1 rounded-lg font-semibold transition-all"
                    style={{ background: 'rgba(163,181,101,0.15)', color: 'var(--cg-sage-dark)', border: '1px solid var(--cg-sage)' }}
                    onMouseEnter={e => { e.currentTarget.style.background = 'var(--cg-sage)'; e.currentTarget.style.color = 'white' }}
                    onMouseLeave={e => { e.currentTarget.style.background = 'rgba(163,181,101,0.15)'; e.currentTarget.style.color = 'var(--cg-sage-dark)' }}
                  >
                    Release
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {filtered.length === 100 && (
          <p className="text-center py-2 text-xs" style={{ color: 'var(--cg-purple-light)', background: 'rgba(196,195,227,0.08)', borderTop: '1px solid rgba(196,195,227,0.3)' }}>
            Showing first 100 rows — use filters to narrow results
          </p>
        )}
      </div>
    </div>
  )
}
