import { useEffect, useState, useRef } from 'react'
import axios from 'axios'
import { PieChart, Pie, Cell, Tooltip, ResponsiveContainer, Legend } from 'recharts'
import { fmtUSD, fmtNum } from '../App'

const API = 'http://localhost:8000'

const PAYER_COLORS = {
  Medicare:     '#504E76',
  Medicaid:     '#A3B565',
  BlueCross:    '#C4C3E3',
  Aetna:        '#FCDD9D',
  UnitedHealth: '#F1642E',
}
const DEFAULT_COLOR = '#A8A6D0'

const RISK_COLOR = {
  CRITICAL: { bg: '#FFF0EB', border: '#F1642E', text: '#B83714' },
  HIGH:     { bg: '#FFF8EC', border: '#FCDD9D', text: '#8A6A00' },
  MEDIUM:   { bg: '#F8FCED', border: '#A3B565', text: '#4A6020' },
  LOW:      { bg: '#F0F0FA', border: '#C4C3E3', text: '#504E76' },
}
const RISK_BADGE = {
  CRITICAL: { bg: '#F1642E', color: 'white' },
  HIGH:     { bg: '#FCDD9D', color: '#6B4A00' },
  MEDIUM:   { bg: '#A3B565', color: 'white' },
  LOW:      { bg: '#C4C3E3', color: '#504E76' },
}

// Animated KPI card
function KpiCard({ label, value, sub, accentColor, icon }) {
  const [visible, setVisible] = useState(false)
  useEffect(() => { const t = setTimeout(() => setVisible(true), 80); return () => clearTimeout(t) }, [])

  return (
    <div
      className="cg-card p-5 transition-all duration-500"
      style={{ opacity: visible ? 1 : 0, transform: visible ? 'translateY(0)' : 'translateY(14px)' }}
    >
      <div className="flex items-start justify-between mb-3">
        <p style={{ color: 'var(--cg-purple-light)', fontSize: '0.8rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.04em' }}>
          {label}
        </p>
        {icon && (
          <span className="text-2xl leading-none">{icon}</span>
        )}
      </div>
      <p className="text-3xl font-extrabold tracking-tight mb-1" style={{ color: accentColor ?? 'var(--cg-purple-dark)' }}>
        {value}
      </p>
      {sub && <p style={{ color: 'var(--cg-purple-light)', fontSize: '0.76rem' }}>{sub}</p>}
      <div className="mt-3 h-1 rounded-full" style={{ background: 'var(--cg-cream-dark)' }}>
        <div className="h-1 rounded-full transition-all duration-700" style={{ width: visible ? '65%' : '0%', background: accentColor ?? 'var(--cg-purple)' }} />
      </div>
    </div>
  )
}

function DeptHeatmap({ data }) {
  if (!data.length) return null
  const max = Math.max(...data.map(d => d.revenue))
  return (
    <div className="cg-card p-5">
      <h2 style={{ color: 'var(--cg-purple-dark)', fontWeight: 700, fontSize: '0.9rem', marginBottom: 14 }}>
        Department Risk Heatmap
      </h2>
      <div className="space-y-2.5">
        {data.slice(0, 8).map(d => {
          const pct = max > 0 ? (d.revenue / max) * 100 : 0
          const barColor = pct > 80 ? '#F1642E' : pct > 50 ? '#FCDD9D' : pct > 25 ? '#A3B565' : '#C4C3E3'
          return (
            <div key={d.department} className="flex items-center gap-3">
              <span style={{ color: 'var(--cg-purple-light)', fontSize: '0.75rem', width: 120, flexShrink: 0 }} className="truncate">
                {d.department}
              </span>
              <div className="flex-1 rounded-full h-5 relative overflow-hidden" style={{ background: 'var(--cg-cream-dark)' }}>
                <div
                  className="h-5 rounded-full flex items-center pl-2 transition-all duration-700"
                  style={{ width: `${Math.max(pct, 8)}%`, background: barColor }}
                >
                  {pct > 25 && (
                    <span className="text-xs font-bold text-white whitespace-nowrap">{fmtUSD(d.revenue)}</span>
                  )}
                </div>
                {pct <= 25 && (
                  <span className="absolute right-2 top-0 h-5 flex items-center text-xs" style={{ color: 'var(--cg-purple-light)' }}>
                    {fmtUSD(d.revenue)}
                  </span>
                )}
              </div>
              <span style={{ color: 'var(--cg-purple-light)', fontSize: '0.72rem', width: 40, textAlign: 'right' }}>
                {fmtNum(d.count)}
              </span>
            </div>
          )
        })}
      </div>
    </div>
  )
}

export default function Dashboard() {
  const [stats,    setStats]    = useState(null)
  const [alerts,   setAlerts]   = useState([])
  const [payers,   setPayers]   = useState([])
  const [deptRisk, setDeptRisk] = useState([])
  const intervalRef = useRef(null)

  const fetchAll = () => {
    axios.get(`${API}/api/dashboard/stats`).then(r => setStats(r.data)).catch(() => {})
    axios.get(`${API}/api/alerts`).then(r => setAlerts(r.data)).catch(() => {})
    axios.get(`${API}/api/dashboard/payer-distribution`).then(r => setPayers(r.data)).catch(() => {})
    axios.get(`${API}/api/dashboard/dept-risk`).then(r => setDeptRisk(r.data)).catch(() => {})
  }

  useEffect(() => {
    fetchAll()
    intervalRef.current = setInterval(fetchAll, 30000)
    return () => clearInterval(intervalRef.current)
  }, [])

  const pieData = payers.length > 0 ? payers : [
    { payer: 'Medicare',     count: 1800 },
    { payer: 'Medicaid',     count: 1200 },
    { payer: 'BlueCross',    count: 900  },
    { payer: 'Aetna',        count: 600  },
    { payer: 'UnitedHealth', count: 501  },
  ]

  return (
    <div className="space-y-6 page-fade-in">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="cg-heading">Dashboard</h1>
          <p className="cg-subheading">Autonomous CMS policy monitoring — live</p>
        </div>
        <div className="flex items-center gap-2 px-4 py-2 rounded-full"
          style={{ background: 'rgba(163,181,101,0.15)', border: '1px solid var(--cg-sage)', color: 'var(--cg-sage-dark)', fontSize: '0.8rem', fontWeight: 600 }}>
          <span className="relative flex h-2 w-2">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full opacity-75" style={{ background: 'var(--cg-sage)' }} />
            <span className="relative inline-flex rounded-full h-2 w-2" style={{ background: 'var(--cg-sage)' }} />
          </span>
          Live Monitoring
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-4 gap-4">
        <KpiCard label="Active Alerts"     value={stats ? fmtNum(stats.active_alerts)  : '—'} sub="CRITICAL + HIGH"       accentColor="var(--cg-orange)" icon="🚨" />
        <KpiCard label="Claims Frozen"     value={stats ? fmtNum(stats.claims_frozen)   : '—'} sub="On compliance hold"    accentColor="var(--cg-peach-dark)" icon="🔒" />
        <KpiCard label="Revenue Protected" value={stats ? fmtUSD(stats.revenue_at_risk) : '—'} sub="Proven by simulation"  accentColor="var(--cg-sage-dark)" icon="💰" />
        <KpiCard label="Scans Today"       value={stats ? fmtNum(stats.scans_today)     : '—'} sub="CMS portals monitored" accentColor="var(--cg-purple)" icon="🛰️" />
      </div>

      {/* Charts row */}
      <div className="grid grid-cols-2 gap-4">
        {/* Payer pie */}
        <div className="cg-card p-5">
          <h2 style={{ color: 'var(--cg-purple-dark)', fontWeight: 700, fontSize: '0.9rem', marginBottom: 8 }}>Claims by Payer</h2>
          <ResponsiveContainer width="100%" height={220}>
            <PieChart>
              <Pie data={pieData} dataKey="count" nameKey="payer"
                cx="50%" cy="50%" innerRadius={55} outerRadius={85} paddingAngle={3}>
                {pieData.map((entry, i) => (
                  <Cell key={i} fill={PAYER_COLORS[entry.payer] ?? DEFAULT_COLOR} />
                ))}
              </Pie>
              <Tooltip
                contentStyle={{ background: 'var(--cg-purple)', border: 'none', borderRadius: 10, color: 'var(--cg-cream)' }}
                formatter={(v, name) => [fmtNum(v) + ' claims', name]}
              />
              <Legend formatter={v => <span style={{ color: 'var(--cg-purple-light)', fontSize: '0.78rem' }}>{v}</span>} />
            </PieChart>
          </ResponsiveContainer>
        </div>

        {/* Dept heatmap */}
        <DeptHeatmap data={deptRisk} />
      </div>

      {/* Alert Feed */}
      <div>
        <h2 style={{ color: 'var(--cg-purple-dark)', fontWeight: 800, fontSize: '1.1rem', marginBottom: 12 }}>Live Alert Feed</h2>
        <div className="space-y-3">
          {alerts.length === 0 && (
            <div className="cg-card p-8 text-center" style={{ color: 'var(--cg-purple-light)' }}>
              No alerts yet. System is monitoring...
            </div>
          )}
          {alerts.map(a => {
            const rc = RISK_COLOR[a.risk_level] ?? RISK_COLOR.LOW
            const rb = RISK_BADGE[a.risk_level] ?? RISK_BADGE.LOW
            return (
              <div key={a.id}
                className="rounded-2xl p-4 transition-all hover:shadow-cg-card"
                style={{ background: rc.bg, border: `1.5px solid ${rc.border}` }}
              >
                <div className="flex items-start gap-4">
                  <div className="flex-1">
                    <div className="flex items-center gap-2 mb-1.5 flex-wrap">
                      <span className="text-xs font-bold px-2.5 py-0.5 rounded-full"
                        style={{ background: rb.bg, color: rb.color }}>
                        {a.risk_level}
                      </span>
                      <span style={{ color: 'var(--cg-purple-light)', fontSize: '0.75rem' }}>
                        {a.source} · {a.created_at?.slice(0, 16)}
                      </span>
                    </div>
                    <p className="font-bold text-sm" style={{ color: rc.text }}>{a.title}</p>
                    <p className="text-sm mt-1 italic" style={{ color: rc.text, opacity: 0.8 }}>"{a.one_liner}"</p>
                    <div className="flex gap-3 mt-2 flex-wrap items-center">
                      {a.cpt_codes?.slice(0, 5).map(c => (
                        <span key={c} className="text-xs px-1.5 py-0.5 rounded font-mono"
                          style={{ background: 'rgba(80,78,118,0.1)', color: 'var(--cg-purple)' }}>{c}</span>
                      ))}
                      <span style={{ color: rc.text, opacity: 0.7, fontSize: '0.75rem' }}>Deadline: {a.deadline || '—'}</span>
                      <span style={{ color: rc.text, opacity: 0.7, fontSize: '0.75rem' }}>
                        Revenue at risk: {fmtUSD(a.financial_impact?.monthly_revenue_at_risk_usd)}
                      </span>
                    </div>
                  </div>
                </div>
                {a.actions?.slice(0, 2).length > 0 && (
                  <div className="mt-3 border-t pt-3" style={{ borderColor: `${rc.border}50` }}>
                    <p className="text-xs font-bold uppercase tracking-wider mb-1" style={{ color: rc.text, opacity: 0.6 }}>Actions</p>
                    <ul className="space-y-1">
                      {a.actions.slice(0, 2).map((ac, i) => (
                        <li key={i} className="text-xs flex gap-2" style={{ color: rc.text }}>
                          <span style={{ opacity: 0.5 }}>→</span>
                          <span>{ac.action} <span style={{ opacity: 0.6 }}>({ac.owner} · {ac.deadline})</span></span>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            )
          })}
        </div>
      </div>
    </div>
  )
}
