import { useEffect, useState, useRef } from 'react'
import axios from 'axios'
import { fmtUSD, fmtNum } from '../App'

const API = 'http://localhost:8000'

const EVENT_META = {
  SCAN_COMPLETE:               { color: '#504E76',  bg: '#F0F0FA', label: 'Scan'      },
  PARSE_COMPLETE:              { color: '#A3B565',  bg: '#F8FCED', label: 'Parse'     },
  RAG_INDEXED:                 { color: '#C4C3E3',  bg: '#F5F5FB', label: 'RAG'       },
  GROQ_ASSESSMENT:             { color: '#FCDD9D',  bg: '#FFFAEE', label: 'Groq LLM'  },
  SIMULATION_RUN:              { color: '#F1642E',  bg: '#FFF0EB', label: 'Simulate'  },
  COMPLIANCE_ACTION_CRITICAL:  { color: '#F1642E',  bg: '#FFF0EB', label: 'CRITICAL'  },
  COMPLIANCE_ACTION_HIGH:      { color: '#FCDD9D',  bg: '#FFF8EC', label: 'HIGH'      },
  COMPLIANCE_ACTION_MEDIUM:    { color: '#A3B565',  bg: '#F8FCED', label: 'MEDIUM'    },
  COMPLIANCE_ACTION_LOW:       { color: '#C4C3E3',  bg: '#F0F0FA', label: 'LOW'       },
  CLAIM_RELEASED:              { color: '#A3B565',  bg: '#F8FCED', label: 'Released'  },
  SCAN_TRIGGER:                { color: '#504E76',  bg: '#F0F0FA', label: 'Manual'    },
}
const DEFAULT_META = { color: '#A8A6D0', bg: '#F5F5FB', label: 'Event' }

function LiveCounter({ value, color }) {
  const [display, setDisplay] = useState(value)
  const rafRef   = useRef(null)
  const prevRef  = useRef(value)

  useEffect(() => {
    const start = prevRef.current
    const end   = value
    if (start === end) return
    let step = 0
    const steps = 30
    const tick = () => {
      step++
      const t = step / steps
      setDisplay(Math.round(start + (end - start) * t))
      if (step < steps) rafRef.current = requestAnimationFrame(tick)
      else prevRef.current = end
    }
    rafRef.current = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(rafRef.current)
  }, [value])

  return <span style={{ color }}>{fmtNum(display)}</span>
}

function AgentPulse({ active }) {
  return (
    <div className="flex items-center gap-2">
      <span className="relative flex h-2.5 w-2.5">
        {active && <span className="animate-ping absolute inline-flex h-full w-full rounded-full opacity-75"
          style={{ background: 'var(--cg-sage)' }} />}
        <span className="relative inline-flex rounded-full h-2.5 w-2.5"
          style={{ background: active ? 'var(--cg-sage)' : 'var(--cg-pastel-dark)' }} />
      </span>
      <span style={{ fontSize: '0.75rem', color: 'var(--cg-purple-light)', fontWeight: 500 }}>
        {active ? 'Agent active' : 'Standby'}
      </span>
    </div>
  )
}

export default function AuditTrail() {
  const [logs,        setLogs]        = useState([])
  const [filter,      setFilter]      = useState('ALL')
  const [newIds,      setNewIds]      = useState(new Set())
  const [agentActive, setAgentActive] = useState(true)
  const lastCount  = useRef(0)
  const initialLoad = useRef(true)

  const fetchLogs = () => {
    axios.get(`${API}/api/audit-log`).then(r => {
      const data = r.data
      if (!initialLoad.current && data.length > lastCount.current) {
        const fresh = new Set(data.slice(0, data.length - lastCount.current).map(d => d.id))
        setNewIds(fresh)
        setTimeout(() => setNewIds(new Set()), 5000)
      }
      lastCount.current = data.length
      initialLoad.current = false
      setLogs(data)
    }).catch(() => {})
  }

  useEffect(() => {
    fetchLogs()
    const poll = setInterval(fetchLogs, 10000)
    const heartbeat = setInterval(() => {
      setAgentActive(false)
      setTimeout(() => setAgentActive(true), 800)
    }, 15000)
    return () => { clearInterval(poll); clearInterval(heartbeat) }
  }, [])

  const eventTypes = ['ALL', ...Array.from(new Set(logs.map(l => l.event_type)))]
  const filtered   = filter === 'ALL' ? logs : logs.filter(l => l.event_type === filter)

  const totalRevenue = logs.reduce((s, l) => s + (l.revenue_protected ?? 0), 0)
  const totalClaims  = logs.reduce((s, l) => s + (l.claims_affected  ?? 0), 0)

  return (
    <div className="space-y-5 page-fade-in">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="cg-heading">Audit Trail</h1>
          <p className="cg-subheading">Every autonomous agent decision, timestamped</p>
        </div>
        <div className="flex items-center gap-5">
          <AgentPulse active={agentActive} />
          <div className="flex gap-3">
            <div className="cg-card px-4 py-2 text-center">
              <p style={{ color: 'var(--cg-purple-light)', fontSize: '0.72rem' }}>Total Events</p>
              <p className="font-bold text-xl" style={{ color: 'var(--cg-purple-dark)' }}>
                <LiveCounter value={logs.length} color="var(--cg-purple-dark)" />
              </p>
            </div>
            <div className="cg-card px-4 py-2 text-center" style={{ borderColor: 'var(--cg-sage)' }}>
              <p style={{ color: 'var(--cg-sage-dark)', fontSize: '0.72rem' }}>Revenue Protected</p>
              <p className="font-bold text-xl" style={{ color: 'var(--cg-sage-dark)' }}>{fmtUSD(totalRevenue)}</p>
            </div>
            <div className="cg-card px-4 py-2 text-center" style={{ borderColor: 'var(--cg-orange)' }}>
              <p style={{ color: 'var(--cg-orange)', fontSize: '0.72rem' }}>Claims Affected</p>
              <p className="font-bold text-xl">
                <LiveCounter value={totalClaims} color="var(--cg-orange)" />
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* 3:17 AM Story */}
      <div className="rounded-2xl p-4"
        style={{ background: 'var(--cg-purple)', border: '1.5px solid var(--cg-purple-dark)' }}>
        <p style={{ color: 'var(--cg-orange-light)', fontSize: '0.72rem', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.06em', marginBottom: 4 }}>
          ⚡ The 3:17 AM Story
        </p>
        <p className="text-sm" style={{ color: 'var(--cg-cream)' }}>
          CMS published a policy change at 3:17:42 AM. By 3:18:35 AM — <strong style={{ color: 'var(--cg-peach)' }}>53 seconds later</strong> —
          43 claims were frozen and $127,400 was protected. Zero human input.
        </p>
      </div>

      {/* Filter chips */}
      <div className="flex gap-1.5 flex-wrap">
        {eventTypes.map(et => {
          const meta   = EVENT_META[et] ?? DEFAULT_META
          const active = filter === et
          return (
            <button key={et} onClick={() => setFilter(et)}
              className="cg-chip"
              style={active ? {
                background: meta.color,
                borderColor: meta.color,
                color: ['#FCDD9D', '#C4C3E3'].includes(meta.color) ? '#504E76' : 'white',
                transform: 'translateY(-1px)',
              } : {}}
            >
              {et === 'ALL' ? 'All Events' : (meta.label ?? et)}
            </button>
          )
        })}
      </div>

      {/* Timeline */}
      <div className="relative">
        <div className="absolute left-5 top-0 bottom-0 w-0.5 rounded-full"
          style={{ background: 'var(--cg-pastel)' }} />
        <div className="space-y-3">
          {filtered.length === 0 && (
            <p className="pl-12" style={{ color: 'var(--cg-purple-light)' }}>No audit events yet.</p>
          )}
          {filtered.map(log => {
            const meta  = EVENT_META[log.event_type] ?? DEFAULT_META
            const isNew = newIds.has(log.id)
            const dotBg = meta.color
            return (
              <div key={log.id} className="relative flex gap-4 pl-12">
                {/* Dot */}
                <div className="absolute left-3.5 top-3 w-3 h-3 rounded-full ring-2"
                  style={{ background: dotBg, ringColor: 'var(--cg-cream)' }}>
                  {isNew && (
                    <span className="absolute inset-0 rounded-full animate-ping opacity-75"
                      style={{ background: dotBg }} />
                  )}
                </div>

                <div
                  className="flex-1 rounded-2xl p-4 transition-all"
                  style={{
                    background: isNew ? meta.bg : 'rgba(255,255,255,0.72)',
                    border: `1.5px solid ${isNew ? meta.color : 'rgba(196,195,227,0.45)'}`,
                    backdropFilter: 'blur(8px)',
                    boxShadow: isNew ? `0 4px 16px ${meta.color}30` : '0 2px 8px rgba(80,78,118,0.07)',
                  }}
                >
                  <div className="flex items-start justify-between gap-4">
                    <div className="flex-1">
                      <div className="flex items-center gap-2 mb-1.5 flex-wrap">
                        <span className="text-xs font-bold px-2 py-0.5 rounded-full"
                          style={{
                            background: meta.color,
                            color: ['#FCDD9D', '#C4C3E3'].includes(meta.color) ? '#504E76' : 'white',
                          }}>
                          {log.event_type}
                        </span>
                        {log.change_id && (
                          <span className="text-xs font-mono font-bold" style={{ color: 'var(--cg-purple)' }}>{log.change_id}</span>
                        )}
                        {isNew && (
                          <span className="text-xs font-bold px-1.5 py-0.5 rounded-full"
                            style={{ background: 'var(--cg-sage)', color: 'white' }}>NEW</span>
                        )}
                        <span className="text-xs" style={{ color: 'var(--cg-purple-light)' }}>{log.decision}</span>
                      </div>

                      {log.actions?.length > 0 && (
                        <ul className="space-y-0.5 mt-2">
                          {log.actions.map((a, j) => (
                            <li key={j} className="text-xs flex gap-1.5" style={{ color: 'var(--cg-purple)' }}>
                              <span style={{ color: 'var(--cg-purple-light)' }}>•</span>{a}
                            </li>
                          ))}
                        </ul>
                      )}

                      <div className="flex gap-4 mt-2 text-xs">
                        {log.claims_affected > 0 && (
                          <span className="font-semibold" style={{ color: 'var(--cg-orange)' }}>{fmtNum(log.claims_affected)} claims</span>
                        )}
                        {log.revenue_protected > 0 && (
                          <span className="font-semibold" style={{ color: 'var(--cg-sage-dark)' }}>{fmtUSD(log.revenue_protected)} protected</span>
                        )}
                      </div>
                    </div>

                    <div className="text-right text-xs whitespace-nowrap" style={{ color: 'var(--cg-purple-light)' }}>
                      {log.timestamp?.slice(0, 19).replace('T', ' ')}
                    </div>
                  </div>
                </div>
              </div>
            )
          })}
        </div>
      </div>
    </div>
  )
}
