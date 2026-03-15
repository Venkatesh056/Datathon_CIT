import React, { useState, useEffect } from 'react';
import axios from 'axios';
import './LivePolicyScan.css';

const API_BASE = 'http://localhost:8000/api';

export default function LivePolicyScan() {
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(false);
  const [selectedResult, setSelectedResult] = useState(null);
  const [showDetail, setShowDetail] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [filter, setFilter] = useState('all');
  
  // Live Policy Scan Trigger State
  const [policyUrl, setPolicyUrl] = useState('');
  const [sourceName, setSourceName] = useState('');
  const [scanLoading, setScanLoading] = useState(false);
  const [scanMessage, setScanMessage] = useState('');

  // Load results on component mount
  useEffect(() => {
    loadResults();
  }, []);

  const loadResults = async () => {
    setLoading(true);
    try {
      const response = await axios.get(`${API_BASE}/scrape_policy/results`);
      setResults(response.data.results || []);
    } catch (error) {
      console.error('Error loading results:', error);
      alert('Failed to load policy scan results');
    } finally {
      setLoading(false);
    }
  };

  const loadDetailedResult = async (filename) => {
    try {
      const response = await axios.get(
        `${API_BASE}/scrape_policy/results/${filename}`
      );
      if (response.data.success) {
        setSelectedResult(response.data.result);
        setShowDetail(true);
      }
    } catch (error) {
      console.error('Error loading result detail:', error);
      alert('Failed to load result details');
    }
  };

  const handleRefresh = async () => {
    setRefreshing(true);
    await loadResults();
    setRefreshing(false);
  };

  const getRiskColor = risk => {
    if (!risk) return '#888';
    switch (risk.toUpperCase()) {
      case 'CRITICAL':
        return '#DC2626';
      case 'HIGH':
        return '#F97316';
      case 'MEDIUM':
        return '#EAB308';
      case 'LOW':
        return '#22C55E';
      default:
        return '#888';
    }
  };

  const formatCurrency = (value) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD',
      maximumFractionDigits: 0,
    }).format(value || 0);
  };

  const formatDate = (isoString) => {
    if (!isoString) return 'N/A';
    const date = new Date(isoString);
    return date.toLocaleDateString() + ' ' + date.toLocaleTimeString();
  };

  // Filter results
  const filteredResults = results.filter(r => {
    if (filter === 'all') return true;
    if (filter === 'changes') return r.has_changes;
    if (filter === 'high-risk') return r.risk_level === 'HIGH' || r.risk_level === 'CRITICAL';
    return true;
  });

  const triggerPolicyScan = async () => {
    if (!policyUrl.trim() || !sourceName.trim()) {
      setScanMessage('Please enter both URL and source name')
      return
    }

    setScanLoading(true)
    setScanMessage('Policy scan started...')

    try {
      const response = await axios.post(`${API_BASE}/scrape_policy`, {
        url: policyUrl,
        source_name: sourceName
      })

      if (response.data.status === 'completed') {
        setScanMessage(`✓ Policy scan completed for ${sourceName}. Refreshing results...`)
        setPolicyUrl('')
        setSourceName('')
        await loadResults()
        setTimeout(() => setScanMessage(''), 3000)
      } else if (response.data.status === 'processing') {
        setScanMessage(`⏳ Policy scan running in background for ${sourceName}...`)
      } else {
        setScanMessage(`⚠️ Policy scan ${response.data.status}: ${response.data.error || 'Unknown error'}`)
      }
    } catch (error) {
      setScanMessage(`❌ Error: ${error.response?.data?.error || error.message}`)
    } finally {
      setScanLoading(false)
    }
  }

  if (showDetail && selectedResult) {
    return <DetailView result={selectedResult} onClose={() => setShowDetail(false)} />;
  }

  return (
    <div style={{ padding: '24px', maxWidth: '1400px', margin: '0 auto' }}>
      {/* Header */}
      <div style={{ marginBottom: '32px' }}>
        <h1 style={{ fontSize: '32px', fontWeight: 'bold', marginBottom: '8px' }}>
          Live Policy Scan Results
        </h1>
        <p style={{ color: '#666', marginBottom: '16px' }}>
          Real-time analysis of policy changes with impact simulation
        </p>
      </div>

      {/* Live Policy Scan Trigger */}
      <div style={{ background: 'linear-gradient(135deg, rgba(196,195,227,0.15), rgba(163,181,101,0.1))', borderRadius: '8px', border: '1.5px solid rgba(196,195,227,0.3)', padding: '20px', marginBottom: '24px' }}>
        <h3 style={{ color: '#5B4B7D', fontWeight: 700, fontSize: '0.9rem', marginBottom: '12px', display: 'flex', alignItems: 'center', gap: '8px' }}>
          🔍 Trigger New Scan
        </h3>
        <p style={{ color: '#7B6BA3', fontSize: '0.8rem', marginBottom: '12px' }}>
          Paste a policy URL below to trigger on-demand analysis with the full intelligence pipeline.
        </p>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr', gap: '10px' }}>
          <input
            type="text"
            placeholder="Enter policy URL (e.g., https://www.bcbs.com/policy)"
            value={policyUrl}
            onChange={(e) => setPolicyUrl(e.target.value)}
            disabled={scanLoading}
            style={{
              padding: '10px 12px',
              borderRadius: '6px',
              border: '1px solid #B3A7D6',
              fontSize: '0.9rem',
              fontFamily: 'monospace',
              outline: 'none',
              background: 'white',
              opacity: scanLoading ? 0.6 : 1,
            }}
            onKeyPress={(e) => e.key === 'Enter' && triggerPolicyScan()}
          />
          <input
            type="text"
            placeholder="Source name (e.g., BCBS, CMS, UnitedHealth)"
            value={sourceName}
            onChange={(e) => setSourceName(e.target.value)}
            disabled={scanLoading}
            style={{
              padding: '10px 12px',
              borderRadius: '6px',
              border: '1px solid #B3A7D6',
              fontSize: '0.9rem',
              outline: 'none',
              background: 'white',
              opacity: scanLoading ? 0.6 : 1,
            }}
            onKeyPress={(e) => e.key === 'Enter' && triggerPolicyScan()}
          />
          <button
            onClick={triggerPolicyScan}
            disabled={scanLoading}
            style={{
              padding: '10px 16px',
              backgroundColor: '#F97316',
              color: 'white',
              border: 'none',
              borderRadius: '6px',
              fontWeight: 600,
              cursor: scanLoading ? 'not-allowed' : 'pointer',
              opacity: scanLoading ? 0.6 : 1,
              transition: 'all 0.2s',
              fontSize: '0.9rem',
            }}
            onMouseEnter={(e) => !scanLoading && (e.target.style.background = '#EA580C')}
            onMouseLeave={(e) => !scanLoading && (e.target.style.background = '#F97316')}
          >
            {scanLoading ? '⏳ Scanning...' : '🚀 Trigger Policy Scan'}
          </button>
          {scanMessage && (
            <div style={{
              padding: '10px 12px',
              borderRadius: '6px',
              fontSize: '0.85rem',
              background: scanMessage.includes('❌') ? 'rgba(241,100,46,0.15)' : scanMessage.includes('⏳') ? 'rgba(252,221,157,0.2)' : 'rgba(163,181,101,0.15)',
              color: scanMessage.includes('❌') ? '#DC2626' : scanMessage.includes('⏳') ? '#8A6A00' : '#3F5D3F',
              border: '1px solid ' + (scanMessage.includes('❌') ? '#FCA5A5' : scanMessage.includes('⏳') ? 'rgba(252,221,157,0.4)' : 'rgba(163,181,101,0.3)'),
            }}>
              {scanMessage}
            </div>
          )}
        </div>
      </div>

      {/* Controls */}
      <div style={{
        display: 'flex',
        gap: '12px',
        marginBottom: '24px',
        alignItems: 'center',
        flexWrap: 'wrap'
      }}>
        <select
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
          style={{
            padding: '8px 12px',
            borderRadius: '6px',
            border: '1px solid #ddd',
            fontSize: '14px'
          }}
        >
          <option value='all'>All Results</option>
          <option value='changes'>With Changes</option>
          <option value='high-risk'>High Risk Only</option>
        </select>

        <button
          onClick={handleRefresh}
          disabled={refreshing}
          style={{
            padding: '8px 16px',
            backgroundColor: '#2563EB',
            color: 'white',
            border: 'none',
            borderRadius: '6px',
            cursor: refreshing ? 'not-allowed' : 'pointer',
            opacity: refreshing ? 0.6 : 1,
            fontSize: '14px'
          }}
        >
          {refreshing ? 'Refreshing...' : 'Refresh'}
        </button>

        <span style={{ color: '#666', fontSize: '14px', marginLeft: 'auto' }}>
          {filteredResults.length} result{filteredResults.length !== 1 ? 's' : ''}
        </span>
      </div>

      {/* Loading State */}
      {loading && (
        <div style={{
          textAlign: 'center',
          padding: '48px',
          color: '#666'
        }}>
          Loading policy scan results...
        </div>
      )}

      {/* Results Table */}
      {!loading && filteredResults.length === 0 && (
        <div style={{
          textAlign: 'center',
          padding: '48px',
          color: '#666',
          backgroundColor: '#f5f5f5',
          borderRadius: '8px'
        }}>
          <p>No policy scan results found. Use the trigger form above to start scanning policies.</p>
        </div>
      )}

      {!loading && filteredResults.length > 0 && (
        <div style={{
          overflowX: 'auto',
          borderRadius: '8px',
          border: '1px solid #ddd'
        }}>
          <table style={{
            width: '100%',
            borderCollapse: 'collapse',
            fontSize: '14px'
          }}>
            <thead>
              <tr style={{ backgroundColor: '#f8f8f8', borderBottom: '2px solid #ddd' }}>
                <th style={{ padding: '12px', textAlign: 'left', fontWeight: '600' }}>Source</th>
                <th style={{ padding: '12px', textAlign: 'left', fontWeight: '600' }}>URL</th>
                <th style={{ padding: '12px', textAlign: 'center', fontWeight: '600' }}>Changes</th>
                <th style={{ padding: '12px', textAlign: 'right', fontWeight: '600' }}>Affected Claims</th>
                <th style={{ padding: '12px', textAlign: 'right', fontWeight: '600' }}>Revenue Loss</th>
                <th style={{ padding: '12px', textAlign: 'center', fontWeight: '600' }}>Risk Level</th>
                <th style={{ padding: '12px', textAlign: 'center', fontWeight: '600' }}>Scan Time</th>
                <th style={{ padding: '12px', textAlign: 'center', fontWeight: '600' }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {filteredResults.map((result, idx) => (
                <tr
                  key={idx}
                  style={{
                    borderBottom: '1px solid #ddd',
                    backgroundColor: idx % 2 === 0 ? '#fff' : '#f9f9f9',
                    ':hover': { backgroundColor: '#f2f2f2' }
                  }}
                >
                  <td style={{ padding: '12px', fontWeight: '500' }}>
                    {result.source || 'Unknown'}
                  </td>
                  <td style={{ padding: '12px', fontSize: '12px', color: '#0066cc', maxWidth: '200px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                    <a href={result.policy_url} target="_blank" rel="noopener noreferrer">
                      {result.policy_url ? result.policy_url.substring(0, 40) + '...' : 'N/A'}
                    </a>
                  </td>
                  <td style={{ padding: '12px', textAlign: 'center' }}>
                    <span style={{
                      padding: '4px 8px',
                      backgroundColor: result.has_changes ? '#FEE2E2' : '#DBEAFE',
                      color: result.has_changes ? '#991B1B' : '#1E40AF',
                      borderRadius: '4px',
                      fontSize: '12px',
                      fontWeight: '500'
                    }}>
                      {result.has_changes ? 'Yes' : 'No'}
                    </span>
                  </td>
                  <td style={{ padding: '12px', textAlign: 'right' }}>
                    {result.affected_claims || 0}
                  </td>
                  <td style={{ padding: '12px', textAlign: 'right' }}>
                    {formatCurrency(result.estimated_revenue_loss)}
                  </td>
                  <td style={{ padding: '12px', textAlign: 'center' }}>
                    <span style={{
                      padding: '4px 8px',
                      backgroundColor: getRiskColor(result.risk_level) + '20',
                      color: getRiskColor(result.risk_level),
                      borderRadius: '4px',
                      fontSize: '12px',
                      fontWeight: '600'
                    }}>
                      {result.risk_level || 'UNKNOWN'}
                    </span>
                  </td>
                  <td style={{ padding: '12px', textAlign: 'center', fontSize: '12px' }}>
                    {formatDate(result.analysis_timestamp)}
                  </td>
                  <td style={{ padding: '12px', textAlign: 'center' }}>
                    <button
                      onClick={() => loadDetailedResult(result.filename)}
                      style={{
                        padding: '6px 12px',
                        backgroundColor: '#0066cc',
                        color: 'white',
                        border: 'none',
                        borderRadius: '4px',
                        cursor: 'pointer',
                        fontSize: '12px'
                      }}
                    >
                      Details
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

// Detail View Component
function DetailView({ result, onClose }) {
  const [activeTab, setActiveTab] = useState('summary');

  const getRiskColor = risk => {
    if (!risk) return '#888';
    switch (risk.toUpperCase()) {
      case 'CRITICAL':
        return '#DC2626';
      case 'HIGH':
        return '#F97316';
      case 'MEDIUM':
        return '#EAB308';
      case 'LOW':
        return '#22C55E';
      default:
        return '#888';
    }
  };

  const formatCurrency = (value) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD',
      maximumFractionDigits: 0,
    }).format(value || 0);
  };

  return (
    <div style={{ padding: '24px', maxWidth: '1200px', margin: '0 auto' }}>
      <div style={{ marginBottom: '24px' }}>
        <button
          onClick={onClose}
          style={{
            padding: '8px 16px',
            backgroundColor: '#f0f0f0',
            border: '1px solid #ddd',
            borderRadius: '6px',
            cursor: 'pointer',
            marginBottom: '16px'
          }}
        >
          ← Back to Results
        </button>

        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'start' }}>
          <div>
            <h1 style={{ fontSize: '28px', fontWeight: 'bold', marginBottom: '8px' }}>
              {result.source || 'Unknown'} - Policy Analysis
            </h1>
            <p style={{ color: '#666' }}>
              {result.policy_url}
            </p>
          </div>
          <div style={{
            padding: '12px 16px',
            backgroundColor: getRiskColor(result.risk_level) + '20',
            color: getRiskColor(result.risk_level),
            borderRadius: '6px',
            fontWeight: 'bold'
          }}>
            {result.risk_level || 'UNKNOWN'} RISK
          </div>
        </div>
      </div>

      {/* Tab Navigation */}
      <div style={{ display: 'flex', gap: '8px', marginBottom: '24px', borderBottom: '2px solid #ddd' }}>
        {['summary', 'rules', 'simulation', 'raw'].map(tab => (
          <button
            key={tab}
            onClick={() => setActiveTab(tab)}
            style={{
              padding: '12px 16px',
              backgroundColor: activeTab === tab ? '#2563EB' : 'transparent',
              color: activeTab === tab ? 'white' : '#666',
              border: 'none',
              borderBottom: activeTab === tab ? '3px solid #2563EB' : 'none',
              cursor: 'pointer',
              fontSize: '14px',
              fontWeight: activeTab === tab ? '600' : 'normal',
              textTransform: 'capitalize'
            }}
          >
            {tab}
          </button>
        ))}
      </div>

      {/* Tab Content */}
      {activeTab === 'summary' && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '16px', marginBottom: '24px' }}>
          <StatCard label="Has Changes" value={result.has_changes ? 'Yes' : 'No'} />
          <StatCard label="Affected Claims" value={result.affected_claims || 0} />
          <StatCard label="Revenue Loss" value={formatCurrency(result.estimated_revenue_loss)} />
          <StatCard label="Risk Level" value={result.risk_level} />
          <StatCard label="Analysis Time" value={new Date(result.analysis_timestamp).toLocaleString()} />
          <StatCard label="Pipeline Duration" value={`${(result.pipeline_duration_seconds || 0).toFixed(2)}s`} />
        </div>
      )}

      {activeTab === 'rules' && (
        <div>
          <h2 style={{ fontSize: '18px', fontWeight: 'bold', marginBottom: '16px' }}>
            Extracted Policy Rules ({(result.extracted_rules || []).length})
          </h2>
          {(result.extracted_rules || []).length === 0 ? (
            <p style={{ color: '#666' }}>No rules extracted from this policy.</p>
          ) : (
            <div style={{ display: 'grid', gap: '12px' }}>
              {(result.extracted_rules || []).map((rule, idx) => (
                <RuleCard key={idx} rule={rule} />
              ))}
            </div>
          )}
        </div>
      )}

      {activeTab === 'simulation' && (
        <div>
          <h2 style={{ fontSize: '18px', fontWeight: 'bold', marginBottom: '16px' }}>
            Claims Impact Simulation
          </h2>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '16px' }}>
            <MetricBox
              label="Affected Claims"
              value={result.affected_claims || 0}
              color="#F97316"
            />
            <MetricBox
              label="Estimated Loss"
              value={formatCurrency(result.estimated_revenue_loss)}
              color="#DC2626"
            />
            <MetricBox
              label="Risk Level"
              value={result.risk_level}
              color={getRiskColor(result.risk_level)}
            />
          </div>
        </div>
      )}

      {activeTab === 'raw' && (
        <div style={{
          backgroundColor: '#f5f5f5',
          padding: '16px',
          borderRadius: '6px',
          overflow: 'auto',
          maxHeight: '600px',
          fontFamily: 'monospace',
          fontSize: '12px'
        }}>
          <pre>{JSON.stringify(result, null, 2)}</pre>
        </div>
      )}
    </div>
  );
}

function StatCard({ label, value }) {
  return (
    <div style={{
      padding: '16px',
      backgroundColor: '#f9f9f9',
      borderRadius: '6px',
      border: '1px solid #ddd'
    }}>
      <p style={{ color: '#666', fontSize: '12px', marginBottom: '8px' }}>{label}</p>
      <p style={{ fontSize: '18px', fontWeight: 'bold' }}>{value}</p>
    </div>
  );
}

function MetricBox({ label, value, color }) {
  return (
    <div style={{
      padding: '20px',
      backgroundColor: color + '15',
      borderRadius: '8px',
      border: `2px solid ${color}`,
      textAlign: 'center'
    }}>
      <p style={{ color: '#666', fontSize: '12px', marginBottom: '8px' }}>{label}</p>
      <p style={{ fontSize: '24px', fontWeight: 'bold', color }}>{value}</p>
    </div>
  );
}

function RuleCard({ rule }) {
  return (
    <div style={{
      padding: '12px',
      backgroundColor: '#f9f9f9',
      borderRadius: '6px',
      border: '1px solid #ddd'
    }}>
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px', marginBottom: '8px' }}>
        <div>
          <p style={{ color: '#666', fontSize: '12px' }}>Rule Type</p>
          <p style={{ fontWeight: '600' }}>{rule.rule_type}</p>
        </div>
        <div>
          <p style={{ color: '#666', fontSize: '12px' }}>Procedure Code</p>
          <p style={{ fontWeight: '600' }}>{rule.procedure_code || 'N/A'}</p>
        </div>
      </div>
      <div>
        <p style={{ color: '#666', fontSize: '12px' }}>Description</p>
        <p style={{ fontSize: '13px' }}>{rule.description}</p>
      </div>
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px', marginTop: '8px' }}>
        <div>
          <p style={{ color: '#666', fontSize: '12px' }}>Action</p>
          <p style={{ fontWeight: '500', fontSize: '13px' }}>{rule.action_on_violation}</p>
        </div>
        <div>
          <p style={{ color: '#666', fontSize: '12px' }}>Severity</p>
          <p style={{ fontWeight: '500', fontSize: '13px', color: rule.severity === 'critical' ? '#DC2626' : rule.severity === 'high' ? '#F97316' : '#3B82F6' }}>
            {rule.severity.toUpperCase()}
          </p>
        </div>
      </div>
    </div>
  );
}
