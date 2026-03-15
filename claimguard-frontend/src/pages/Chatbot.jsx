import { useState, useEffect, useRef, useMemo } from 'react'
import axios from 'axios'

const API = 'http://localhost:8000'

const REQUIRED_DEPARTMENTS = [
  'Orthopedics',
  'Gastroenterology',
  'Neurology',
  'Family Medicine',
  'Internal Medicine',
  'Endocrinology',
  'Laboratory',
  'Cardiology',
]

const REQUIRED_CODE_TYPES = ['CPT', 'ICD']

const CATEGORY_META = {
  reimbursement_policy: { label: 'Reimbursement',      bg: '#F0F0FA',  color: '#504E76',  border: '#C4C3E3' },
  compliance:           { label: 'Compliance',          bg: '#FFF8EC',  color: '#8A6A00',  border: '#FCDD9D' },
  coverage_restriction: { label: 'Coverage Restricted', bg: '#FFF0EB',  color: '#B83714',  border: '#F1642E' },
  coverage_added:       { label: 'Coverage Added',      bg: '#F8FCED',  color: '#4A6020',  border: '#A3B565' },
  fee_schedule:         { label: 'Fee Schedule',        bg: '#FFF0EB',  color: '#B83714',  border: '#F1642E' },
  safety_alert:         { label: 'Safety Alert',        bg: '#FFF0EB',  color: '#B83714',  border: '#F1642E' },
}

const SUGGESTIONS = [
  'What does CPT27447 mean and what action should billing take?',
  'Why was prior authorization added for arthroplasty?',
  'Which claims may be denied under the new MRI documentation rules?',
  'What is the reimbursement impact of the fee schedule reduction?',
  'How does the CGM coverage restriction affect Endocrinology?',
  'What steps should the billing team take for colonoscopy claims?',
]

function CategoryBadge({ cat }) {
  const m = CATEGORY_META[cat] ?? { label: cat, bg: '#F0F0FA', color: '#504E76', border: '#C4C3E3' }
  return (
    <span className="inline-block text-xs font-bold px-2.5 py-0.5 rounded-full"
      style={{ background: m.bg, color: m.color, border: `1px solid ${m.border}` }}>
      {m.label}
    </span>
  )
}

function PolicyCard({ policy, onExplain, explaining }) {
  return (
    <div className="cg-card p-4 space-y-2" style={{ background: 'rgba(253,248,226,0.85)' }}>
      <div className="flex items-start justify-between gap-3">
        <div className="flex-1">
          <div className="flex items-center gap-2 flex-wrap">
            <span className="text-xs font-mono font-bold px-2 py-0.5 rounded"
              style={{ background: 'rgba(80,78,118,0.1)', color: 'var(--cg-purple)' }}>
              {policy.code}
            </span>
            <CategoryBadge cat={policy.category} />
          </div>
          <p className="font-bold mt-1.5 leading-snug text-sm" style={{ color: 'var(--cg-purple-dark)' }}>{policy.title}</p>
        </div>
        <button
          onClick={() => onExplain(policy.code)}
          disabled={explaining === policy.code}
          className="cg-btn shrink-0 text-xs"
          style={{ padding: '6px 12px', background: explaining === policy.code ? 'var(--cg-pastel-dark)' : undefined }}
        >
          {explaining === policy.code ? 'Loading…' : 'Explain with AI'}
        </button>
      </div>
      <div className="grid grid-cols-3 gap-2 text-xs">
        {[['Department', policy.department], ['Source', policy.source_organization], ['Effective', policy.effective_date]].map(([k, v]) => (
          <div key={k}>
            <span style={{ color: 'var(--cg-purple-light)' }}>{k}</span>
            <p className="font-semibold" style={{ color: 'var(--cg-purple-dark)' }}>{v}</p>
          </div>
        ))}
      </div>
      <p className="text-xs leading-relaxed" style={{ color: 'var(--cg-purple-light)' }}>{policy.description}</p>
    </div>
  )
}

function ExplainModal({ data, onClose }) {
  if (!data) return null
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4"
      style={{ background: 'rgba(58,56,86,0.5)', backdropFilter: 'blur(6px)' }}>
      <div className="rounded-2xl w-full max-w-2xl max-h-[90vh] overflow-y-auto shadow-cg-strong"
        style={{ background: 'white', border: '1.5px solid var(--cg-pastel)' }}>
        <div className="sticky top-0 px-5 py-4 flex items-center justify-between"
          style={{ background: 'var(--cg-purple)', borderBottom: '1px solid var(--cg-purple-dark)' }}>
          <div>
            <span className="text-xs font-mono font-bold" style={{ color: 'var(--cg-peach)' }}>{data.code}</span>
            <p className="font-bold mt-0.5 leading-snug" style={{ color: 'var(--cg-cream)' }}>{data.title}</p>
          </div>
          <button onClick={onClose} className="text-xl leading-none" style={{ color: 'rgba(253,248,226,0.7)' }}>✕</button>
        </div>
        <div className="p-5 space-y-3">
          <div className="grid grid-cols-3 gap-3 text-xs">
            {[['Department', data.department], ['Source', data.source_organization], ['Effective', data.effective_date]].map(([k, v]) => (
              <div key={k} className="cg-card px-3 py-2">
                <span style={{ color: 'var(--cg-purple-light)', fontSize: '0.7rem' }}>{k}</span>
                <p className="font-bold mt-0.5" style={{ color: 'var(--cg-purple-dark)' }}>{v}</p>
              </div>
            ))}
          </div>
          <div className="rounded-xl p-4 text-sm leading-relaxed whitespace-pre-wrap"
            style={{ background: 'var(--cg-cream)', border: '1px solid var(--cg-pastel)', color: 'var(--cg-purple-dark)' }}>
            {data.explanation
              ?.split(/\*\*(.*?)\*\*/g)
              .map((part, i) =>
                i % 2 === 1
                  ? <strong key={i} className="block mt-3 mb-1" style={{ color: 'var(--cg-purple)' }}>{part}</strong>
                  : <span key={i}>{part}</span>
              )}
          </div>
        </div>
      </div>
    </div>
  )
}

function MarkdownAnswer({ text }) {
  const parts = text.split(/\*\*(.*?)\*\*/g)
  return (
    <div className="text-sm leading-relaxed space-y-0.5" style={{ color: 'var(--cg-purple-dark)' }}>
      {parts.map((part, i) =>
        i % 2 === 1
          ? <strong key={i} className="block mt-2" style={{ color: 'var(--cg-purple)' }}>{part}</strong>
          : <span key={i}>{part}</span>
      )}
    </div>
  )
}

export default function Chatbot({ onClose }) {
  const [filters, setFilters]         = useState({
    sources: [],
    codes: [],
    departments: [],
    code_types: [],
    purposes: [],
  })
  const [source, setSource]           = useState('All')
  const [code, setCode]               = useState('All')
  const [dept, setDept]               = useState('All')
  const [codeType, setCodeType]       = useState('All')
  const [purpose, setPurpose]         = useState('All')
  const [messages, setMessages]       = useState([{
    role: 'assistant',
    text: "Hello! I'm your **Healthcare Regulatory Intelligence Assistant**.\n\nSelect filters above to scope your search by payer, code, or department — then ask me anything about policy updates, prior auth requirements, reimbursement changes, or compliance rules.",
  }])
  const [input, setInput]             = useState('')
  const [loading, setLoading]         = useState(false)
  const [explaining, setExplaining]   = useState(null)
  const [explainData, setExplainData] = useState(null)
  const [latestPolicies, setLatestPolicies] = useState([])
  const [scanStatus, setScanStatus]     = useState({ source: 'All', last_scan_by_source: {}, checked_at: '' })
  const [scanLoading, setScanLoading]   = useState(false)
  const [scanMessage, setScanMessage]   = useState('')
  const [scanDetails, setScanDetails]   = useState([])
  const [syncedDrawerOpen, setSyncedDrawerOpen] = useState(false)
  const [syncedSource, setSyncedSource] = useState('All')
  const [syncedPolicies, setSyncedPolicies] = useState([])
  const [syncedLoading, setSyncedLoading] = useState(false)
  const bottomRef = useRef(null)
  const inputRef  = useRef(null)

  const departmentOptions = useMemo(() => {
    const seen = new Set()
    const merged = [...REQUIRED_DEPARTMENTS, ...(filters.departments ?? [])]
    return merged.filter((d) => {
      const deptName = String(d ?? '').trim()
      if (!deptName || seen.has(deptName)) return false
      seen.add(deptName)
      return true
    })
  }, [filters.departments])

  const codeTypeOptions = useMemo(() => {
    const seen = new Set()
    const merged = [...REQUIRED_CODE_TYPES, ...(filters.code_types ?? [])]
    return merged.filter((t) => {
      const codeTypeName = String(t ?? '').trim().toUpperCase()
      if (!codeTypeName || seen.has(codeTypeName)) return false
      seen.add(codeTypeName)
      return true
    })
  }, [filters.code_types])

  useEffect(() => {
    axios.get(`${API}/api/chatbot/filters`).then(({ data }) => {
      setFilters({
        sources: data.sources ?? [],
        codes: data.codes ?? [],
        departments: data.departments ?? [],
        code_types: data.code_types ?? [],
        purposes: data.purposes ?? data.categories ?? [],
      })
    }).catch(() => {})
  }, [])

  const fetchScanStatus = async (scope = source) => {
    try {
      const { data } = await axios.get(`${API}/api/scan/status`, { params: { source: scope } })
      setScanStatus(data)
    } catch {
      setScanStatus({ source: scope, last_scan_by_source: {}, checked_at: '' })
    }
  }

  useEffect(() => {
    fetchScanStatus(source)
  }, [source])

  useEffect(() => {
    const handler = (e) => { if (e.key === 'Escape') onClose?.() }
    window.addEventListener('keydown', handler)
    return () => window.removeEventListener('keydown', handler)
  }, [onClose])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, loading])

  const sendMessage = async (question) => {
    const q = (question ?? input).trim()
    if (!q || loading) return
    setInput('')
    setMessages(prev => [...prev, { role: 'user', text: q }])
    setLoading(true)
    try {
      const { data } = await axios.post(`${API}/api/chatbot/query`, {
        question: q,
        source,
        code,
        department: dept,
        code_type: codeType,
        purpose,
      })
      setLatestPolicies(data.policies ?? [])
      setMessages(prev => [...prev, {
        role: 'assistant',
        text: data.answer,
        policies: data.policies ?? [],
        liveUpdates: data.live_updates ?? [],
      }])
    } catch {
      setMessages(prev => [...prev, {
        role: 'assistant',
        text: 'Sorry, I could not reach the server. Please ensure the backend is running.',
      }])
    }
    setLoading(false)
    inputRef.current?.focus()
  }

  const handleRescan = async () => {
    if (scanLoading) return
    setScanLoading(true)
    setScanMessage('')
    setScanDetails([])
    try {
      const { data } = await axios.post(`${API}/api/scan/trigger`, null, { params: { source } })
      const changed = Number(data.changes_detected ?? 0)
      const details = (data.updates ?? []).map((u) => ({
        payer: u.payer || u.source || 'Unknown source',
        source: u.source || u.payer || 'Unknown source',
        documentsIngested: Number(u.documents_ingested ?? 0),
      }))
      setScanDetails(details)
      if (changed > 0) {
        setScanMessage(`Checked live payer portal and synced DB. ${changed} source update(s) detected.`)
      } else {
        setScanMessage('Live payer portal check complete. No new changes detected.')
      }
      await fetchScanStatus(source)
    } catch {
      setScanMessage('Could not run re-scan right now. Please ensure backend is running.')
    }
    setScanLoading(false)
  }

  const openSyncedDrawer = async (scope = source) => {
    setSyncedSource(scope || 'All')
    setSyncedDrawerOpen(true)
    setSyncedLoading(true)
    try {
      const { data } = await axios.get(`${API}/api/policy-changes`, {
        params: { source: scope || 'All', limit: 25 },
      })
      setSyncedPolicies(data ?? [])
    } catch {
      setSyncedPolicies([])
    }
    setSyncedLoading(false)
  }

  const handleExplain = async (policyCode) => {
    setExplaining(policyCode)
    try {
      const { data } = await axios.get(`${API}/api/chatbot/explain/${policyCode}`)
      setExplainData(data)
    } catch {
      setExplainData({ code: policyCode, title: 'Error', explanation: 'Could not load explanation.' })
    }
    setExplaining(null)
  }

  const activeFilterCount = [source, code, dept, codeType, purpose].filter(v => v !== 'All').length
  const lastScanValue = scanStatus?.last_scan_by_source?.[source] || scanStatus?.last_scan_by_source?.All || ''

  return (
    <div className="flex flex-col h-full">

      {/* ── Header ──────────────────────────────────────────────── */}
      <div className="flex-none px-6 pt-5 pb-4"
        style={{ background: 'var(--cg-purple)', borderBottom: '1px solid var(--cg-purple-dark)' }}>
        <div className="flex items-center gap-3 mb-4">
          <button onClick={onClose}
            className="flex items-center gap-1.5 text-sm font-semibold transition-colors group"
            style={{ color: 'rgba(253,248,226,0.65)' }}
            onMouseEnter={e => e.currentTarget.style.color = 'var(--cg-cream)'}
            onMouseLeave={e => e.currentTarget.style.color = 'rgba(253,248,226,0.65)'}
          >
            <svg className="w-4 h-4 group-hover:-translate-x-0.5 transition-transform" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
            </svg>
            Back
          </button>
          <div className="w-px h-5" style={{ background: 'rgba(255,255,255,0.2)' }} />
          <div className="w-9 h-9 rounded-xl flex items-center justify-center text-lg shadow-lg"
            style={{ background: 'var(--cg-orange)' }}>🏥</div>
          <div>
            <h1 className="text-xl font-extrabold" style={{ color: 'var(--cg-cream)' }}>Healthcare Regulatory Intelligence</h1>
            <p style={{ color: 'rgba(253,248,226,0.6)', fontSize: '0.78rem' }}>AI-powered policy search across payers, codes &amp; departments</p>
          </div>
          {activeFilterCount > 0 && (
            <span className="ml-auto text-xs font-bold px-2.5 py-1 rounded-full"
              style={{ background: 'var(--cg-orange)', color: 'white' }}>
              {activeFilterCount} filter{activeFilterCount > 1 ? 's' : ''} active
            </span>
          )}
        </div>

        {/* Filters */}
        <div className="grid grid-cols-1 md:grid-cols-5 gap-3">
          {[
            { label: 'Company / Source', value: source, set: setSource, options: filters.sources },
            { label: 'Code',             value: code,   set: setCode,   options: filters.codes   },
            { label: 'Department',       value: dept,   set: setDept,   options: departmentOptions },
            { label: 'Code Type',        value: codeType, set: setCodeType, options: codeTypeOptions },
            { label: 'Purpose',          value: purpose, set: setPurpose, options: filters.purposes },
          ].map(f => (
            <div key={f.label}>
              <label className="block text-xs font-semibold mb-1" style={{ color: 'rgba(253,248,226,0.55)' }}>{f.label}</label>
              <select
                value={f.value}
                onChange={e => f.set(e.target.value)}
                className="cg-input w-full"
                style={{ background: 'rgba(255,255,255,0.12)', color: 'var(--cg-cream)', borderColor: 'rgba(196,195,227,0.3)' }}
              >
                <option value="All" style={{ background: 'var(--cg-purple)', color: 'var(--cg-cream)' }}>All {f.label}s</option>
                {f.options.map(o => <option key={o} value={o} style={{ background: 'var(--cg-purple)', color: 'var(--cg-cream)' }}>{o}</option>)}
              </select>
            </div>
          ))}
        </div>

        <div className="mt-3 flex flex-col md:flex-row md:items-center md:justify-between gap-2">
          <p className="text-xs" style={{ color: 'rgba(253,248,226,0.75)' }}>
            Last scan{source !== 'All' ? ` (${source})` : ''}: {lastScanValue || 'Not available yet'}
          </p>
          <button
            onClick={handleRescan}
            disabled={scanLoading}
            className="cg-btn text-xs"
            style={{
              padding: '7px 12px',
              background: scanLoading ? 'var(--cg-pastel-dark)' : 'var(--cg-orange)',
              color: 'white',
              borderColor: 'transparent',
            }}
          >
            {scanLoading ? 'Re-scanning…' : 'Re-scan now'}
          </button>
        </div>

        {scanMessage && (
          <div className="mt-2 text-xs rounded-lg px-3 py-2"
            style={{ background: 'rgba(255,255,255,0.14)', color: 'var(--cg-cream)', border: '1px solid rgba(253,248,226,0.2)' }}>
            {scanMessage}
            {scanDetails.length > 0 && (
              <div className="mt-1.5 space-y-1" style={{ color: 'rgba(253,248,226,0.9)' }}>
                {scanDetails.map((d, idx) => (
                  <button
                    key={`${d.payer}-${idx}`}
                    onClick={() => openSyncedDrawer(d.payer)}
                    className="block text-left w-full underline"
                    style={{ textDecorationColor: 'rgba(253,248,226,0.55)' }}
                  >
                    • {d.payer}: {d.documentsIngested} document(s) ingested
                  </button>
                ))}
              </div>
            )}
          </div>
        )}
      </div>

      {/* ── Body ────────────────────────────────────────────────── */}
      <div className="flex-1 flex overflow-hidden" style={{ background: 'var(--cg-cream)' }}>

        {/* Chat column */}
        <div className="flex-1 flex flex-col overflow-hidden">

          {/* Messages */}
          <div className="flex-1 overflow-y-auto px-5 py-4 space-y-4">
            {/* Suggestion chips */}
            {messages.length === 1 && (
              <div className="space-y-2">
                <p className="text-xs font-bold uppercase tracking-wider" style={{ color: 'var(--cg-purple-light)' }}>Try asking</p>
                <div className="flex flex-wrap gap-2">
                  {SUGGESTIONS.map(s => (
                    <button key={s} onClick={() => sendMessage(s)}
                      className="text-xs px-3 py-1.5 rounded-full border transition-all"
                      style={{ background: 'white', borderColor: 'var(--cg-pastel)', color: 'var(--cg-purple)' }}
                      onMouseEnter={e => { e.currentTarget.style.borderColor = 'var(--cg-purple)'; e.currentTarget.style.background = 'var(--cg-pastel)' }}
                      onMouseLeave={e => { e.currentTarget.style.borderColor = 'var(--cg-pastel)'; e.currentTarget.style.background = 'white' }}
                    >{s}</button>
                  ))}
                </div>
              </div>
            )}

            {messages.map((m, i) => (
              <div key={i} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                <div className={`max-w-[85%] rounded-2xl px-4 py-3`}
                  style={m.role === 'user' ? {
                    background: 'var(--cg-orange)',
                    color: 'white',
                    borderBottomRightRadius: 4,
                  } : {
                    background: 'rgba(255,255,255,0.85)',
                    border: '1.5px solid rgba(196,195,227,0.5)',
                    borderBottomLeftRadius: 4,
                    backdropFilter: 'blur(8px)',
                  }}>
                  {m.role === 'assistant'
                    ? (
                      <>
                        {m.liveUpdates?.length > 0 && (
                          <div className="mb-2 text-xs rounded-lg px-3 py-2"
                            style={{ background: 'rgba(74,96,32,0.08)', color: '#3E5617', border: '1px solid rgba(74,96,32,0.25)' }}>
                            <p className="font-semibold">Checked live payer portal and synced DB</p>
                            <div className="mt-1 space-y-0.5">
                              {m.liveUpdates.map((u, idx) => (
                                <div key={`${u}-${idx}`}>• {u}</div>
                              ))}
                            </div>
                            <button
                              onClick={() => openSyncedDrawer(source)}
                              className="mt-2 text-xs font-semibold underline"
                              style={{ textDecorationColor: 'rgba(62,86,23,0.45)' }}
                            >
                              View latest synced policies
                            </button>
                          </div>
                        )}
                        <MarkdownAnswer text={m.text} />
                      </>
                    )
                    : <p className="text-sm" style={{ color: 'white' }}>{m.text}</p>}

                  {m.role === 'assistant' && m.policies?.length > 0 && (
                    <div className="mt-3 space-y-2">
                      {m.policies.map(p => (
                        <PolicyCard key={p.code} policy={p} onExplain={handleExplain} explaining={explaining} />
                      ))}
                    </div>
                  )}
                </div>
              </div>
            ))}

            {/* Typing indicator */}
            {loading && (
              <div className="flex justify-start">
                <div className="rounded-2xl rounded-bl-sm px-4 py-3"
                  style={{ background: 'rgba(255,255,255,0.85)', border: '1.5px solid rgba(196,195,227,0.5)' }}>
                  <div className="flex items-center gap-1.5">
                    {[0, 150, 300].map(delay => (
                      <div key={delay} className="w-2 h-2 rounded-full animate-bounce"
                        style={{ background: 'var(--cg-purple-light)', animationDelay: `${delay}ms` }} />
                    ))}
                  </div>
                </div>
              </div>
            )}
            <div ref={bottomRef} />
          </div>

          {/* Input bar */}
          <div className="flex-none px-5 py-3" style={{ borderTop: '1px solid rgba(196,195,227,0.4)', background: 'var(--cg-cream-dark)' }}>
            <div className="flex items-end gap-2">
              <textarea
                ref={inputRef}
                rows={1}
                value={input}
                onChange={e => setInput(e.target.value)}
                onKeyDown={e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendMessage() } }}
                placeholder="Ask a question about policy updates, reimbursement, prior auth, compliance…"
                className="cg-input flex-1 resize-none"
                style={{ minHeight: 42 }}
              />
              <button
                onClick={() => sendMessage()}
                disabled={!input.trim() || loading}
                className="cg-btn shrink-0 w-10 h-10 flex items-center justify-center"
                style={{ padding: 0, borderRadius: 12 }}
              >
                <svg className="w-4 h-4 rotate-90" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8" />
                </svg>
              </button>
            </div>
            <p className="text-xs mt-1.5" style={{ color: 'var(--cg-purple-light)' }}>Press Enter to send · Shift+Enter for new line</p>
          </div>
        </div>

        {/* Right panel: policy table */}
        {latestPolicies.length > 0 && (
          <div className="w-80 flex-none overflow-y-auto"
            style={{ borderLeft: '1px solid rgba(196,195,227,0.4)', background: 'white' }}>
            <div className="px-4 py-3" style={{ borderBottom: '1px solid rgba(196,195,227,0.35)', background: 'var(--cg-purple)' }}>
              <p className="text-xs font-bold uppercase tracking-wider" style={{ color: 'rgba(253,248,226,0.7)' }}>
                Matched Policies ({latestPolicies.length})
              </p>
            </div>
            <div className="p-3 space-y-2">
              {latestPolicies.map(p => (
                <div key={p.code}
                  className="cg-card p-3 space-y-1.5"
                  style={{ background: 'rgba(253,248,226,0.8)' }}>
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-mono font-bold" style={{ color: 'var(--cg-purple)' }}>{p.code}</span>
                    <CategoryBadge cat={p.category} />
                  </div>
                  <p className="text-xs font-bold leading-snug" style={{ color: 'var(--cg-purple-dark)' }}>{p.title}</p>
                  <div className="flex justify-between text-xs" style={{ color: 'var(--cg-purple-light)' }}>
                    <span>{p.department}</span>
                    <span>{p.effective_date}</span>
                  </div>
                  <button
                    onClick={() => handleExplain(p.code)}
                    disabled={explaining === p.code}
                    className="w-full text-xs py-1.5 rounded-lg font-semibold transition-all"
                    style={{ background: 'var(--cg-pastel)', color: 'var(--cg-purple-dark)', border: '1px solid var(--cg-pastel-dark)' }}
                    onMouseEnter={e => { e.currentTarget.style.background = 'var(--cg-purple)'; e.currentTarget.style.color = 'var(--cg-cream)' }}
                    onMouseLeave={e => { e.currentTarget.style.background = 'var(--cg-pastel)'; e.currentTarget.style.color = 'var(--cg-purple-dark)' }}
                  >
                    {explaining === p.code ? 'Loading…' : 'Explain Policy with AI'}
                  </button>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {explainData && <ExplainModal data={explainData} onClose={() => setExplainData(null)} />}

      {syncedDrawerOpen && (
        <div className="fixed inset-0 z-40">
          <div
            className="absolute inset-0"
            style={{ background: 'rgba(58,56,86,0.35)' }}
            onClick={() => setSyncedDrawerOpen(false)}
          />
          <aside
            className="absolute right-0 top-0 h-full w-full max-w-md shadow-cg-strong"
            style={{ background: 'white', borderLeft: '1px solid var(--cg-pastel)' }}
          >
            <div className="px-4 py-3 flex items-center justify-between"
              style={{ background: 'var(--cg-purple)', borderBottom: '1px solid var(--cg-purple-dark)' }}>
              <div>
                <p className="text-xs uppercase font-bold tracking-wider" style={{ color: 'rgba(253,248,226,0.75)' }}>
                  Latest Synced Policies
                </p>
                <p className="text-sm font-bold" style={{ color: 'var(--cg-cream)' }}>{syncedSource}</p>
              </div>
              <button onClick={() => setSyncedDrawerOpen(false)} style={{ color: 'rgba(253,248,226,0.8)' }}>Close</button>
            </div>
            <div className="p-3 overflow-y-auto h-[calc(100%-62px)] space-y-2" style={{ background: 'var(--cg-cream)' }}>
              {syncedLoading && (
                <div className="cg-card p-3 text-sm" style={{ color: 'var(--cg-purple-dark)' }}>
                  Loading synced policies...
                </div>
              )}

              {!syncedLoading && syncedPolicies.length === 0 && (
                <div className="cg-card p-3 text-sm" style={{ color: 'var(--cg-purple-dark)' }}>
                  No recent synced policies found for this source.
                </div>
              )}

              {!syncedLoading && syncedPolicies.map((p) => (
                <div key={p.id} className="cg-card p-3" style={{ background: 'white' }}>
                  <p className="text-xs font-mono font-bold" style={{ color: 'var(--cg-purple)' }}>{p.id}</p>
                  <p className="text-sm font-bold mt-1" style={{ color: 'var(--cg-purple-dark)' }}>{p.title || 'Untitled policy update'}</p>
                  <div className="mt-1 flex items-center justify-between text-xs" style={{ color: 'var(--cg-purple-light)' }}>
                    <span>{p.source || p.payer || 'Unknown source'}</span>
                    <span>{p.detected_at || p.effective_date || ''}</span>
                  </div>
                </div>
              ))}
            </div>
          </aside>
        </div>
      )}
    </div>
  )
}
