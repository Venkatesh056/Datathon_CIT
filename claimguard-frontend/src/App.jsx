import { useState, useEffect, useCallback, useRef } from 'react'
import Dashboard   from './pages/Dashboard'
import PolicyRadar from './pages/PolicyRadar'
import ClaimsAtRisk from './pages/ClaimsAtRisk'
import SimResults  from './pages/SimResults'
import AuditTrail  from './pages/AuditTrail'
import Chatbot     from './pages/Chatbot'
import RegulatoryIntelligence from './pages/RegulatoryIntelligence'
import RegulatoryAdmin from './pages/RegulatoryAdmin'
import LivePolicyScan from './pages/LivePolicyScan'
import './index.css'

export const fmtUSD = v =>
  new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: 0 }).format(v ?? 0)

export const fmtNum = v =>
  new Intl.NumberFormat('en-US').format(v ?? 0)

const NAV = [
  { id: 'dashboard',  label: 'Dashboard',    icon: '📊' },
  { id: 'radar',      label: 'Policy Radar', icon: '🛰️' },
  { id: 'claims',     label: 'Claims at Risk', icon: '⚠️' },
  { id: 'simulation', label: 'Sim Results',  icon: '🔬' },
  { id: 'regulation', label: 'Regulations',  icon: '⚖️' },
  { id: 'scan',       label: 'Live Scan',    icon: '🔍' },
  { id: 'admin',      label: 'Admin',        icon: '⚙️' },
  { id: 'audit',      label: 'Audit Trail',  icon: '📋' },
]

const PAGE_COMPONENTS = {
  dashboard:  <Dashboard />,
  radar:      <PolicyRadar />,
  claims:     <ClaimsAtRisk />,
  simulation: <SimResults />,
  regulation: <RegulatoryIntelligence />,
  scan:       <LivePolicyScan />,
  admin:      <RegulatoryAdmin />,
  audit:      <AuditTrail />,
}

export default function App() {
  const [currentIdx, setCurrentIdx] = useState(0)
  const [prevIdx,    setPrevIdx]    = useState(null)
  const [direction,  setDirection]  = useState('right') // 'right' = going forward
  const [animating,  setAnimating]  = useState(false)
  const [showChatbot, setShowChatbot] = useState(false)
  const [prevPageForChat, setPrevPageForChat] = useState(0)
  const animRef = useRef(false)

  const goToIdx = useCallback((idx, dir) => {
    if (animRef.current || idx === currentIdx) return
    animRef.current = true
    setAnimating(true)
    setPrevIdx(currentIdx)
    setDirection(dir ?? (idx > currentIdx ? 'right' : 'left'))
    setCurrentIdx(idx)
    setTimeout(() => {
      setPrevIdx(null)
      setAnimating(false)
      animRef.current = false
    }, 460)
  }, [currentIdx])

  const goNext = useCallback(() => {
    goToIdx((currentIdx + 1) % NAV.length, 'right')
  }, [currentIdx, goToIdx])

  const goPrev = useCallback(() => {
    goToIdx((currentIdx - 1 + NAV.length) % NAV.length, 'left')
  }, [currentIdx, goToIdx])

  // Keyboard navigation
  useEffect(() => {
    const handler = (e) => {
      if (showChatbot) return
      if (e.key === 'ArrowRight') goNext()
      if (e.key === 'ArrowLeft')  goPrev()
    }
    window.addEventListener('keydown', handler)
    return () => window.removeEventListener('keydown', handler)
  }, [goNext, goPrev, showChatbot])

  const openChatbot = () => {
    setPrevPageForChat(currentIdx)
    setShowChatbot(true)
  }
  const closeChatbot = () => setShowChatbot(false)

  const currentPage = NAV[currentIdx]

  // Determine slide classes
  const enterClass = direction === 'right' ? 'slide-enter-right' : 'slide-enter-left'
  const exitClass  = direction === 'right' ? 'slide-exit-left'  : 'slide-exit-right'

  return (
    <div className="flex flex-col h-screen overflow-hidden" style={{ background: 'var(--cg-cream)' }}>

      {/* ── Top Navigation ─────────────────────────────────────────── */}
      <nav
        className="flex-none z-50 flex items-center justify-between px-6 py-3 shadow-cg-card"
        style={{ background: 'var(--cg-purple)', borderBottom: '1px solid var(--cg-purple-dark)' }}
      >
        {/* Logo */}
        <div className="flex items-center gap-2.5">
          <span className="relative flex h-2.5 w-2.5">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full opacity-75"
              style={{ background: 'var(--cg-sage)' }} />
            <span className="relative inline-flex rounded-full h-2.5 w-2.5"
              style={{ background: 'var(--cg-sage)' }} />
          </span>
          <span className="font-extrabold text-lg tracking-tight" style={{ color: 'var(--cg-cream)' }}>
            Claim<span style={{ color: 'var(--cg-orange)' }}>Guard</span> AI
          </span>
        </div>

        {/* Page tabs */}
        <div className="flex gap-1">
          {NAV.map((n, i) => {
            const isActive = i === currentIdx
            return (
              <button
                key={n.id}
                onClick={() => goToIdx(i, i > currentIdx ? 'right' : 'left')}
                className="flex items-center gap-1.5 px-4 py-1.5 rounded-lg text-sm font-semibold transition-all duration-200"
                style={{
                  background: isActive ? 'var(--cg-orange)' : 'transparent',
                  color: isActive ? 'white' : 'rgba(253,248,226,0.65)',
                  boxShadow: isActive ? '0 2px 10px rgba(241,100,46,0.35)' : 'none',
                  transform: isActive ? 'translateY(-1px)' : 'none',
                }}
                onMouseEnter={e => { if (!isActive) e.currentTarget.style.color = 'var(--cg-cream)' }}
                onMouseLeave={e => { if (!isActive) e.currentTarget.style.color = 'rgba(253,248,226,0.65)' }}
              >
                <span className="text-base leading-none">{n.icon}</span>
                <span>{n.label}</span>
              </button>
            )
          })}
        </div>

        {/* Right side: slide counter */}
        <div className="flex items-center gap-2" style={{ color: 'rgba(253,248,226,0.55)', fontSize: '0.8rem' }}>
          <span className="font-bold" style={{ color: 'var(--cg-cream)' }}>{currentIdx + 1}</span>
          <span>/</span>
          <span>{NAV.length}</span>
          <span className="ml-2 text-xs font-medium" style={{ color: 'rgba(253,248,226,0.45)' }}>
            ← → to navigate
          </span>
        </div>
      </nav>

      {/* ── Slide Viewport ─────────────────────────────────────────── */}
      <div className="slide-viewport flex-1 relative">

        {/* Prev arrow */}
        <button
          onClick={goPrev}
          className="slide-arrow"
          style={{ left: '12px', color: 'var(--cg-purple)' }}
          title="Previous page (← key)"
        >
          <svg width="20" height="20" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M15 19l-7-7 7-7" />
          </svg>
        </button>

        {/* Next arrow */}
        <button
          onClick={goNext}
          className="slide-arrow"
          style={{ right: '12px', color: 'var(--cg-purple)' }}
          title="Next page (→ key)"
        >
          <svg width="20" height="20" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M9 5l7 7-7 7" />
          </svg>
        </button>

        {/* Exiting slide */}
        {animating && prevIdx !== null && (
          <div className={`slide-page ${exitClass}`} style={{ pointerEvents: 'none' }}>
            <div className="p-6 max-w-screen-2xl mx-auto pb-20">
              {PAGE_COMPONENTS[NAV[prevIdx].id]}
            </div>
          </div>
        )}

        {/* Active slide */}
        <div
          key={currentIdx}
          className={`slide-page ${animating ? enterClass : ''}`}
        >
          <div className="p-6 max-w-screen-2xl mx-auto pb-20">
            {PAGE_COMPONENTS[currentPage.id]}
          </div>
        </div>

        {/* ── Dot indicators ─────────────────────────────────────── */}
        <div
          className="fixed bottom-5 left-1/2 flex items-center gap-2 px-4 py-2 rounded-full z-40"
          style={{
            transform: 'translateX(-50%)',
            background: 'rgba(80,78,118,0.12)',
            backdropFilter: 'blur(12px)',
            border: '1px solid rgba(196,195,227,0.4)',
          }}
        >
          {NAV.map((n, i) => (
            <button
              key={n.id}
              onClick={() => goToIdx(i, i > currentIdx ? 'right' : 'left')}
              className={`slide-dot ${i === currentIdx ? 'active' : ''}`}
              title={n.label}
            />
          ))}
        </div>

      </div>

      {/* ── Chatbot overlay ────────────────────────────────────────── */}
      {showChatbot && (
        <div className="fixed inset-0 z-50" style={{ background: 'var(--cg-cream)' }}>
          <Chatbot onClose={closeChatbot} />
        </div>
      )}

      {/* ── Floating chatbot button ─────────────────────────────── */}
      {!showChatbot && (
        <button
          onClick={openChatbot}
          title="Healthcare Regulatory Intelligence Chatbot"
          className="fixed bottom-6 right-6 z-50 w-14 h-14 rounded-full flex items-center justify-center group"
          style={{
            background: 'linear-gradient(135deg, var(--cg-orange), var(--cg-orange-dark))',
            boxShadow: '0 6px 24px rgba(241,100,46,0.4)',
          }}
          onMouseEnter={e => { e.currentTarget.style.transform = 'scale(1.1)'; e.currentTarget.style.boxShadow = '0 8px 30px rgba(241,100,46,0.55)' }}
          onMouseLeave={e => { e.currentTarget.style.transform = 'scale(1)'; e.currentTarget.style.boxShadow = '0 6px 24px rgba(241,100,46,0.4)' }}
        >
          <span className="absolute inset-0 rounded-full animate-ping opacity-20"
            style={{ background: 'var(--cg-orange)' }} />
          <svg className="w-6 h-6 text-white relative z-10" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
              d="M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-4 4v-4z" />
          </svg>
          <span
            className="absolute right-16 text-xs px-2.5 py-1.5 rounded-lg whitespace-nowrap opacity-0 group-hover:opacity-100 transition-opacity pointer-events-none border shadow-lg"
            style={{
              background: 'var(--cg-purple)',
              color: 'var(--cg-cream)',
              borderColor: 'var(--cg-purple-light)',
            }}
          >
            Regulatory Chatbot
          </span>
        </button>
      )}
    </div>
  )
}
