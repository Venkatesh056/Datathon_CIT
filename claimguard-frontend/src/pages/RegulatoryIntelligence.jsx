import React, { useState, useEffect } from 'react';
import axios from 'axios';

const RegulatoryIntelligence = () => {
  const [dashboard, setDashboard] = useState(null);
  const [updates, setUpdates] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedCategory, setSelectedCategory] = useState('all');
  const [expandedUpdate, setExpandedUpdate] = useState(null);
  const [analysisPanel, setAnalysisPanel] = useState(null);

  useEffect(() => {
    fetchDashboard();
    fetchUpdates();
  }, [selectedCategory]);

  const fetchDashboard = async () => {
    try {
      const response = await axios.get('http://localhost:8000/api/regulatory/dashboard');
      setDashboard(response.data.dashboard);
    } catch (error) {
      console.error('Error fetching dashboard:', error);
    }
  };

  const fetchUpdates = async () => {
    try {
      setLoading(true);
      const params = new URLSearchParams();
      if (selectedCategory !== 'all') {
        params.append('category', selectedCategory);
      }
      params.append('limit', '50');
      
      const response = await axios.get(`http://localhost:8000/api/regulatory/updates?${params}`);
      setUpdates(response.data.updates);
    } catch (error) {
      console.error('Error fetching updates:', error);
    } finally {
      setLoading(false);
    }
  };

  const analyzeUpdate = async (update) => {
    try {
      setAnalysisPanel(null); // Clear previous
      
      const requestBody = {
        title: update.title,
        description: update.description || update.change_description || '',
        source_name: update.source_organization
      };

      if (update.update_type === 'compliance_regulation') {
        const response = await axios.post('http://localhost:8000/api/regulatory/compliance-analysis', requestBody);
        setAnalysisPanel({
          type: 'compliance',
          data: response.data.analysis,
          report: response.data.report
        });
      } else if (update.update_type === 'medical_safety_update') {
        const response = await axios.post('http://localhost:8000/api/regulatory/safety-analysis', requestBody);
        setAnalysisPanel({
          type: 'safety',
          data: response.data.analysis,
          report: response.data.report
        });
      }
    } catch (error) {
      console.error('Error analyzing update:', error);
    }
  };

  const getCategoryColor = (category) => {
    const colors = {
      reimbursement_policy: 'from-blue-600 to-blue-400',
      compliance_regulation: 'from-red-600 to-red-400',
      medical_safety_update: 'from-orange-600 to-orange-400',
      clinical_guideline_update: 'from-green-600 to-green-400'
    };
    return colors[category] || 'from-gray-600 to-gray-400';
  };

  const getCategoryLabel = (category) => {
    const labels = {
      reimbursement_policy: '💰 Reimbursement Policy',
      compliance_regulation: '⚖️ Compliance Regulation',
      medical_safety_update: '🚨 Medical Safety',
      clinical_guideline_update: '📋 Clinical Guideline'
    };
    return labels[category] || category;
  };

  const getRiskColor = (severity) => {
    if (severity === 'critical') return 'bg-red-100 border-red-400 text-red-900';
    if (severity === 'serious') return 'bg-orange-100 border-orange-400 text-orange-900';
    if (severity === 'warning') return 'bg-yellow-100 border-yellow-400 text-yellow-900';
    return 'bg-blue-100 border-blue-400 text-blue-900';
  };

  return (
    <div className="min-h-screen" style={{ backgroundColor: 'var(--cg-bg-primary)' }}>
      {/* Header */}
      <div className="sticky top-0 z-40 border-b" style={{ borderColor: 'var(--cg-border)', backgroundColor: 'var(--cg-bg-secondary)' }}>
        <div className="max-w-7xl mx-auto px-4 py-6">
          <h1 className="text-3xl font-bold flex items-center gap-2" style={{ color: 'var(--cg-text-primary)' }}>
            🏥 Regulatory Intelligence Platform
          </h1>
          <p className="text-sm mt-2" style={{ color: 'var(--cg-text-secondary)' }}>
            Monitor compliance, medical safety, reimbursement, and clinical guideline updates across all regulatory sources
          </p>
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-4 py-8">
        {/* Category Filter */}
        <div className="mb-8 flex gap-2 flex-wrap">
          <button
            onClick={() => setSelectedCategory('all')}
            className={`px-4 py-2 rounded-lg font-medium transition ${
              selectedCategory === 'all'
                ? 'bg-gradient-to-r from-purple-600 to-purple-400 text-white'
                : 'border'
            }`}
            style={
              selectedCategory !== 'all'
                ? { borderColor: 'var(--cg-border)', color: 'var(--cg-text-primary)' }
                : {}
            }
          >
            All Updates
          </button>
          <button
            onClick={() => setSelectedCategory('reimbursement_policy')}
            className={`px-4 py-2 rounded-lg font-medium transition ${
              selectedCategory === 'reimbursement_policy'
                ? 'bg-gradient-to-r from-blue-600 to-blue-400 text-white'
                : 'border'
            }`}
            style={
              selectedCategory !== 'reimbursement_policy'
                ? { borderColor: 'var(--cg-border)', color: 'var(--cg-text-primary)' }
                : {}
            }
          >
            💰 Reimbursement
          </button>
          <button
            onClick={() => setSelectedCategory('compliance_regulation')}
            className={`px-4 py-2 rounded-lg font-medium transition ${
              selectedCategory === 'compliance_regulation'
                ? 'bg-gradient-to-r from-red-600 to-red-400 text-white'
                : 'border'
            }`}
            style={
              selectedCategory !== 'compliance_regulation'
                ? { borderColor: 'var(--cg-border)', color: 'var(--cg-text-primary)' }
                : {}
            }
          >
            ⚖️ Compliance
          </button>
          <button
            onClick={() => setSelectedCategory('medical_safety_update')}
            className={`px-4 py-2 rounded-lg font-medium transition ${
              selectedCategory === 'medical_safety_update'
                ? 'bg-gradient-to-r from-orange-600 to-orange-400 text-white'
                : 'border'
            }`}
            style={
              selectedCategory !== 'medical_safety_update'
                ? { borderColor: 'var(--cg-border)', color: 'var(--cg-text-primary)' }
                : {}
            }
          >
            🚨 Medical Safety
          </button>
          <button
            onClick={() => setSelectedCategory('clinical_guideline_update')}
            className={`px-4 py-2 rounded-lg font-medium transition ${
              selectedCategory === 'clinical_guideline_update'
                ? 'bg-gradient-to-r from-green-600 to-green-400 text-white'
                : 'border'
            }`}
            style={
              selectedCategory !== 'clinical_guideline_update'
                ? { borderColor: 'var(--cg-border)', color: 'var(--cg-text-primary)' }
                : {}
            }
          >
            📋 Guidelines
          </button>
        </div>

        {/* Dashboard Cards (3-Category Summary) */}
        {dashboard && (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
            {/* Reimbursement Card */}
            {dashboard.reimbursement_policy && (
              <div
                className={`bg-gradient-to-br ${getCategoryColor('reimbursement_policy')} rounded-xl p-6 shadow-lg hover:shadow-xl transition`}
                style={{ color: '#7B5BA3' }}
              >
                <h3 className="text-lg font-bold mb-2">💰 Reimbursement Policy</h3>
                <p className="text-3xl font-bold mb-3" style={{ color: '#7B5BA3' }}>{dashboard.reimbursement_policy.count}</p>
                <p className="text-sm opacity-90 mb-4" style={{ color: '#7B5BA3' }}>{dashboard.reimbursement_policy.description}</p>
                <button
                  onClick={() => setSelectedCategory('reimbursement_policy')}
                  className="text-sm bg-white bg-opacity-20 hover:bg-opacity-30 px-3 py-1 rounded transition"
                >
                  View Updates →
                </button>
              </div>
            )}

            {/* Compliance Card */}
            {dashboard.compliance_regulation && (
              <div
                className={`bg-gradient-to-br ${getCategoryColor('compliance_regulation')} rounded-xl p-6 shadow-lg hover:shadow-xl transition`}
                style={{ color: '#7B5BA3' }}
              >
                <h3 className="text-lg font-bold mb-2">⚖️ Compliance Regulation</h3>
                <p className="text-3xl font-bold mb-3" style={{ color: '#7B5BA3' }}>{dashboard.compliance_regulation.count}</p>
                <p className="text-sm opacity-90 mb-4" style={{ color: '#7B5BA3' }}>{dashboard.compliance_regulation.description}</p>
                <button
                  onClick={() => setSelectedCategory('compliance_regulation')}
                  className="text-sm bg-white bg-opacity-20 hover:bg-opacity-30 px-3 py-1 rounded transition"
                >
                  View Updates →
                </button>
              </div>
            )}

            {/* Medical Safety Card */}
            {dashboard.medical_safety_update && (
              <div
                className={`bg-gradient-to-br ${getCategoryColor('medical_safety_update')} rounded-xl p-6 shadow-lg hover:shadow-xl transition`}
                style={{ color: '#7B5BA3' }}
              >
                <h3 className="text-lg font-bold mb-2">🚨 Medical Safety</h3>
                <p className="text-3xl font-bold mb-3" style={{ color: '#7B5BA3' }}>{dashboard.medical_safety_update.count}</p>
                <p className="text-sm opacity-90 mb-4" style={{ color: '#7B5BA3' }}>{dashboard.medical_safety_update.description}</p>
                <button
                  onClick={() => setSelectedCategory('medical_safety_update')}
                  className="text-sm bg-white bg-opacity-20 hover:bg-opacity-30 px-3 py-1 rounded transition"
                >
                  View Updates →
                </button>
              </div>
            )}
          </div>
        )}

        {/* Main Content Area with Updates and Analysis */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Updates List (Left/Main) */}
          <div className="lg:col-span-2">
            <div
              className="rounded-xl border"
              style={{ borderColor: 'var(--cg-border)', backgroundColor: 'var(--cg-bg-secondary)' }}
            >
              <div className="p-6 border-b" style={{ borderColor: 'var(--cg-border)' }}>
                <h2 className="text-xl font-bold flex items-center gap-2" style={{ color: 'var(--cg-text-primary)' }}>
                  📰 Regulatory Updates
                </h2>
                <p className="text-sm mt-2" style={{ color: 'var(--cg-text-secondary)' }}>
                  {updates.length} updates found
                </p>
              </div>

              <div className="divide-y" style={{ borderColor: 'var(--cg-border)' }}>
                {loading ? (
                  <div className="p-6 text-center" style={{ color: 'var(--cg-text-secondary)' }}>
                    Loading updates...
                  </div>
                ) : updates.length === 0 ? (
                  <div className="p-6 text-center" style={{ color: 'var(--cg-text-secondary)' }}>
                    No updates found in this category
                  </div>
                ) : (
                  updates.map((update, idx) => (
                    <div
                      key={idx}
                      className="p-4 hover:bg-opacity-50 cursor-pointer transition"
                      style={{ backgroundColor: 'var(--cg-bg-primary)' }}
                      onClick={() => {
                        setExpandedUpdate(expandedUpdate === idx ? null : idx);
                        analyzeUpdate(update);
                      }}
                    >
                      <div className="flex items-start gap-3">
                        <div className="flex-1">
                          <h4
                            className="font-bold mb-1"
                            style={{ color: 'var(--cg-text-primary)' }}
                          >
                            {update.title}
                          </h4>
                          <div className="flex items-center gap-2 flex-wrap mb-2">
                            <span
                              className="text-xs px-2 py-1 rounded"
                              style={{
                                backgroundColor: 'var(--cg-accent)',
                                color: '#7B5BA3'
                              }}
                            >
                              {getCategoryLabel(update.category || update.update_type)}
                            </span>
                            <span
                              className="text-xs px-2 py-1 rounded"
                              style={{
                                backgroundColor: 'var(--cg-border)',
                                color: 'var(--cg-text-secondary)'
                              }}
                            >
                              {update.source_organization}
                            </span>
                            {update.department && (
                              <span
                                className="text-xs px-2 py-1 rounded"
                                style={{
                                  backgroundColor: 'var(--cg-border)',
                                  color: 'var(--cg-text-secondary)'
                                }}
                              >
                                {update.department}
                              </span>
                            )}
                          </div>
                          <p
                            className="text-sm line-clamp-2"
                            style={{ color: 'var(--cg-text-secondary)' }}
                          >
                            {update.description || update.change_description}
                          </p>
                          <p
                            className="text-xs mt-2"
                            style={{ color: 'var(--cg-text-tertiary)' }}
                          >
                            {new Date(update.detected_at || update.effective_date).toLocaleDateString()}
                          </p>
                        </div>
                        <div className="text-2xl">
                          {expandedUpdate === idx ? '▼' : '▶'}
                        </div>
                      </div>

                      {/* Expanded Details */}
                      {expandedUpdate === idx && (
                        <div
                          className="mt-4 pt-4 border-t"
                          style={{ borderColor: 'var(--cg-border)' }}
                        >
                          <p
                            className="text-sm mb-3"
                            style={{ color: 'var(--cg-text-secondary)' }}
                          >
                            {update.description || update.change_description}
                          </p>
                          <button
                            onClick={(e) => {
                              e.stopPropagation();
                              analyzeUpdate(update);
                            }}
                            className="text-sm px-3 py-2 rounded border transition hover:bg-opacity-10"
                            style={{
                              borderColor: 'var(--cg-accent)',
                              color: 'var(--cg-accent)'
                            }}
                          >
                            Detailed Analysis →
                          </button>
                        </div>
                      )}
                    </div>
                  ))
                )}
              </div>
            </div>
          </div>

          {/* Analysis Panel (Right) */}
          <div>
            {analysisPanel && (
              <div
                className="rounded-xl border sticky top-24"
                style={{ borderColor: 'var(--cg-border)', backgroundColor: 'var(--cg-bg-secondary)' }}
              >
                <div className="p-6 border-b" style={{ borderColor: 'var(--cg-border)' }}>
                  <h3
                    className="font-bold flex items-center gap-2"
                    style={{ color: 'var(--cg-text-primary)' }}
                  >
                    {analysisPanel.type === 'compliance' ? '⚖️ Compliance Analysis' : '🚨 Safety Analysis'}
                  </h3>
                </div>

                <div className="p-6 overflow-y-auto max-h-96">
                  {analysisPanel.type === 'compliance' && (
                    <div className="space-y-4">
                      <div>
                        <p
                          className="text-xs font-bold mb-1"
                          style={{ color: 'var(--cg-text-tertiary)' }}
                        >
                          RISK LEVEL
                        </p>
                        <p
                          className="text-lg font-bold"
                          style={{ color: 'var(--cg-accent)' }}
                        >
                          {analysisPanel.data.risk_level?.toUpperCase()}
                        </p>
                      </div>

                      <div>
                        <p
                          className="text-xs font-bold mb-2"
                          style={{ color: 'var(--cg-text-tertiary)' }}
                        >
                          AFFECTED DEPARTMENTS
                        </p>
                        <div className="space-y-1">
                          {analysisPanel.data.affected_departments?.map((dept, i) => (
                            <span
                              key={i}
                              className="block text-sm px-2 py-1 rounded"
                              style={{
                                backgroundColor: 'var(--cg-border)',
                                color: 'var(--cg-text-secondary)'
                              }}
                            >
                              {dept}
                            </span>
                          ))}
                        </div>
                      </div>

                      <div>
                        <p
                          className="text-xs font-bold mb-2"
                          style={{ color: 'var(--cg-text-tertiary)' }}
                        >
                          DEADLINE
                        </p>
                        <p
                          className="text-sm"
                          style={{ color: 'var(--cg-text-primary)' }}
                        >
                          {analysisPanel.data.deadline}
                        </p>
                      </div>

                      <div>
                        <p
                          className="text-xs font-bold mb-2"
                          style={{ color: 'var(--cg-text-tertiary)' }}
                        >
                          ACTIONS
                        </p>
                        <ul className="space-y-1 text-sm">
                          {analysisPanel.data.recommended_actions?.slice(0, 4).map((action, i) => (
                            <li key={i} style={{ color: 'var(--cg-text-secondary)' }}>
                              • {action}
                            </li>
                          ))}
                        </ul>
                      </div>
                    </div>
                  )}

                  {analysisPanel.type === 'safety' && (
                    <div className="space-y-4">
                      <div>
                        <p
                          className="text-xs font-bold mb-1"
                          style={{ color: 'var(--cg-text-tertiary)' }}
                        >
                          SEVERITY
                        </p>
                        <div
                          className={`text-sm font-bold px-2 py-1 rounded border w-fit ${getRiskColor(analysisPanel.data.severity)}`}
                        >
                          {analysisPanel.data.severity?.toUpperCase()}
                        </div>
                      </div>

                      {analysisPanel.data.affected_products?.length > 0 && (
                        <div>
                          <p
                            className="text-xs font-bold mb-2"
                            style={{ color: 'var(--cg-text-tertiary)' }}
                          >
                            AFFECTED PRODUCTS
                          </p>
                          <div className="space-y-1">
                            {analysisPanel.data.affected_products.slice(0, 3).map((product, i) => (
                              <span
                                key={i}
                                className="block text-sm px-2 py-1 rounded"
                                style={{
                                  backgroundColor: 'var(--cg-border)',
                                  color: 'var(--cg-text-secondary)'
                                }}
                              >
                                {product.name}
                              </span>
                            ))}
                          </div>
                        </div>
                      )}

                      <div>
                        <p
                          className="text-xs font-bold mb-2"
                          style={{ color: 'var(--cg-text-tertiary)' }}
                        >
                          IMMEDIATE ACTIONS
                        </p>
                        <ul className="space-y-1 text-sm">
                          {analysisPanel.data.clinical_actions?.slice(0, 4).map((action, i) => (
                            <li key={i} style={{ color: 'var(--cg-text-secondary)' }}>
                              • {action}
                            </li>
                          ))}
                        </ul>
                      </div>

                      <div>
                        <p
                          className="text-xs font-bold mb-2"
                          style={{ color: 'var(--cg-text-tertiary)' }}
                        >
                          TIMELINE
                        </p>
                        <p
                          className="text-sm"
                          style={{ color: 'var(--cg-text-primary)' }}
                        >
                          {analysisPanel.data.timeline}
                        </p>
                      </div>
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default RegulatoryIntelligence;
