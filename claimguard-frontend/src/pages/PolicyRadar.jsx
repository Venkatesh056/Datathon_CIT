import { useEffect, useState } from 'react'
import axios from 'axios'

const API = 'http://localhost:8000'

const TYPE_META = {
  COVERAGE_RESTRICTED: { label: 'Coverage Restricted', bg: '#FFF8EC', text: '#8A6A00', border: '#FCDD9D' },
  COVERAGE_REMOVED:    { label: 'Coverage Removed',    bg: '#FFF0EB', text: '#B83714', border: '#F1642E' },
  COVERAGE_ADDED:      { label: 'Coverage Added',      bg: '#F8FCED', text: '#4A6020', border: '#A3B565' },
  PA_REQUIRED:         { label: 'Prior Auth Required', bg: '#FDFAE8', text: '#6B4A00', border: '#FCDD9D' },
  PA_REMOVED:          { label: 'Prior Auth Removed',  bg: '#F0F0FA', text: '#504E76', border: '#C4C3E3' },
  FEE_DECREASE:        { label: 'Fee Decrease',        bg: '#FFF0EB', text: '#B83714', border: '#F1642E' },
  FEE_INCREASE:        { label: 'Fee Increase',        bg: '#F8FCED', text: '#4A6020', border: '#A3B565' },
  POLICY_UPDATE:       { label: 'Policy Update',       bg: '#F0F0FA', text: '#504E76', border: '#A8A6D0' },
}

const SOURCE_LABEL = {
  CMS_NCD:          'CMS NCD',
  CMS_LCD:          'CMS LCD',
  CMS_FEE_SCHEDULE: 'CMS Fee Schedule',
  AETNA_CPB:        'Aetna CPB',
  AETNA_PA:         'Aetna PA',
  BCBS_MEDICAL:     'BCBS Medical',
  BCBS_PA:          'BCBS PA',
  UHC_REIMBURSEMENT:'UHC Reimbursement',
}

function TypeBadge({ type }) {
  const meta = TYPE_META[type] ?? { label: type, bg: '#F0F0FA', text: '#504E76', border: '#A8A6D0' }
  return (
    <span
      className="inline-block text-xs font-bold px-2.5 py-0.5 rounded-full whitespace-nowrap"
      style={{ background: meta.bg, color: meta.text, border: `1px solid ${meta.border}` }}
    >
      {meta.label}
    </span>
  )
}

export default function PolicyRadar() {
  const [changes, setChanges] = useState([])
  const [filter,  setFilter]  = useState('')
  const [typeFilter, setTypeFilter] = useState('ALL')

  useEffect(() => {
    axios.get(`${API}/api/policy-changes`).then(r => setChanges(r.data)).catch(() => {})
  }, [])

  const allTypes = ['ALL', ...Object.keys(TYPE_META).filter(k =>
    changes.some(c => c.change_type === k)
  )]

  const filtered = changes.filter(c => {
    const text = filter.toLowerCase()
    const matchText = !text ||
      c.title.toLowerCase().includes(text) ||
      c.source.toLowerCase().includes(text) ||
      (TYPE_META[c.change_type]?.label ?? c.change_type).toLowerCase().includes(text) ||
      c.payer?.toLowerCase().includes(text)
    const matchType = typeFilter === 'ALL' || c.change_type === typeFilter
    return matchText && matchType
  })

  return (
    <div className="space-y-5 page-fade-in">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="cg-heading">Policy Radar</h1>
          <p className="cg-subheading">{changes.length} active policy changes detected</p>
        </div>
        <input
          className="cg-input w-60"
          placeholder="Search title, payer, source…"
          value={filter}
          onChange={e => setFilter(e.target.value)}
        />
      </div>

      {/* Type filter chips */}
      <div className="flex flex-wrap gap-2">
        {allTypes.map(t => {
          const meta = TYPE_META[t]
          const active = typeFilter === t
          return (
            <button
              key={t}
              onClick={() => setTypeFilter(t)}
              className="cg-chip transition-all"
              style={active ? {
                background: meta?.bg ?? 'var(--cg-orange)',
                borderColor: meta?.border ?? 'var(--cg-orange)',
                color: meta?.text ?? 'white',
                transform: 'translateY(-1px)',
                boxShadow: '0 2px 8px rgba(80,78,118,0.15)',
              } : {}}
            >
              {t === 'ALL' ? 'All Types' : (meta?.label ?? t)}
              {t !== 'ALL' && (
                <span className="ml-1.5 opacity-70">
                  {changes.filter(c => c.change_type === t).length}
                </span>
              )}
            </button>
          )
        })}
      </div>

      {/* Table */}
      <div className="cg-card overflow-hidden p-0">
        <table className="w-full cg-table">
          <thead>
            <tr>
              <th className="text-left">Title</th>
              <th className="text-left">Source</th>
              <th className="text-left">Change Type</th>
              <th className="text-left">Payer</th>
              <th className="text-left">Effective</th>
              <th className="text-left">CPT Codes</th>
              <th className="text-left">Detected</th>
            </tr>
          </thead>
          <tbody>
            {filtered.length === 0 && (
              <tr>
                <td colSpan={7} className="text-center py-10" style={{ color: 'var(--cg-purple-light)' }}>
                  No policy changes match your filters.
                </td>
              </tr>
            )}
            {filtered.map(c => (
              <tr key={c.id}
                className="transition-colors cursor-default"
                style={{ borderBottom: '1px solid rgba(196,195,227,0.3)' }}
              >
                <td className="max-w-xs">
                  <span className="line-clamp-2 leading-snug font-semibold" style={{ color: 'var(--cg-purple-dark)' }}>
                    {c.title}
                  </span>
                </td>
                <td style={{ color: 'var(--cg-purple-light)', whiteSpace: 'nowrap' }}>
                  {SOURCE_LABEL[c.source] ?? c.source}
                </td>
                <td><TypeBadge type={c.change_type} /></td>
                <td style={{ color: 'var(--cg-purple)', whiteSpace: 'nowrap', fontWeight: 500 }}>{c.payer}</td>
                <td style={{ color: 'var(--cg-purple-light)', whiteSpace: 'nowrap' }}>{c.effective_date}</td>
                <td>
                  <div className="flex flex-wrap gap-1">
                    {c.affected_cpt_codes?.slice(0, 4).map(code => (
                      <span key={code}
                        className="text-xs px-1.5 py-0.5 rounded font-mono font-bold"
                        style={{ background: 'rgba(80,78,118,0.1)', color: 'var(--cg-purple)' }}>
                        {code}
                      </span>
                    ))}
                    {c.affected_cpt_codes?.length > 4 && (
                      <span style={{ color: 'var(--cg-purple-light)', fontSize: '0.72rem' }}>
                        +{c.affected_cpt_codes.length - 4}
                      </span>
                    )}
                  </div>
                </td>
                <td style={{ color: 'var(--cg-purple-light)', fontSize: '0.75rem', whiteSpace: 'nowrap' }}>
                  {c.detected_at?.slice(0, 16).replace('T', ' ')}
                </td>
              </tr>
            ))}
          </tbody>
        </table>

        {/* Footer */}
        <div className="px-4 py-2.5 text-xs font-medium"
          style={{ borderTop: '1px solid rgba(196,195,227,0.35)', color: 'var(--cg-purple-light)', background: 'rgba(196,195,227,0.08)' }}>
          Showing {filtered.length} of {changes.length} policy changes
        </div>
      </div>
    </div>
  )
}
