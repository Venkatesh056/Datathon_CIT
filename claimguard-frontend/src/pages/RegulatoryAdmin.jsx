import React, { useState, useEffect } from 'react';
import axios from 'axios';

const RegulatoryAdmin = () => {
  const [activeTab, setActiveTab] = useState('monitoring');
  const [monitoringStatus, setMonitoringStatus] = useState(null);
  const [alertRules, setAlertRules] = useState([]);
  const [analytics, setAnalytics] = useState(null);
  const [webhooks, setWebhooks] = useState([]);
  const [loading, setLoading] = useState(false);

  // Form states
  const [newRuleForm, setNewRuleForm] = useState({
    name: '',
    department: '',
    update_type: 'all',
    severity_threshold: 'high',
    channels: [],
    recipients: ''
  });

  const [newWebhook, setNewWebhook] = useState({
    url: '',
    description: ''
  });

  useEffect(() => {
    loadData();
  }, [activeTab]);

  const loadData = async () => {
    setLoading(true);
    try {
      if (activeTab === 'monitoring') {
        const response = await axios.get('http://localhost:8000/api/regulatory/monitor/status');
        setMonitoringStatus(response.data);
      } else if (activeTab === 'rules') {
        const response = await axios.get('http://localhost:8000/api/regulatory/rules');
        setAlertRules(response.data.rules);
      } else if (activeTab === 'analytics') {
        const response = await axios.get('http://localhost:8000/api/regulatory/analytics/executive-summary');
        setAnalytics(response.data);
      } else if (activeTab === 'webhooks') {
        const response = await axios.get('http://localhost:8000/api/regulatory/notifications/webhooks');
        setWebhooks(response.data.webhooks);
      }
    } catch (error) {
      console.error('Error loading data:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateRule = async (e) => {
    e.preventDefault();
    try {
      const payload = {
        ...newRuleForm,
        recipients: newRuleForm.recipients.split(',').map(r => r.trim())
      };
      await axios.post('http://localhost:8000/api/regulatory/rules/create', payload);
      setNewRuleForm({
        name: '',
        department: '',
        update_type: 'all',
        severity_threshold: 'high',
        channels: [],
        recipients: ''
      });
      loadData();
    } catch (error) {
      console.error('Error creating rule:', error);
    }
  };

  const handleCreateWebhook = async (e) => {
    e.preventDefault();
    try {
      await axios.post('http://localhost:8000/api/regulatory/notifications/webhooks/register', newWebhook);
      setNewWebhook({ url: '', description: '' });
      loadData();
    } catch (error) {
      console.error('Error registering webhook:', error);
    }
  };

  const handleCheckSource = async (sourceId) => {
    try {
      const response = await axios.post(`http://localhost:8000/api/regulatory/monitor/check/${sourceId}`);
      alert(`Check completed: ${response.data.updates_found} updates found`);
      loadData();
    } catch (error) {
      console.error('Error checking source:', error);
    }
  };

  const handleImportDefaults = async () => {
    try {
      const response = await axios.post('http://localhost:8000/api/regulatory/rules/import-defaults');
      alert(`Imported ${response.data.inserted} default rules`);
      loadData();
    } catch (error) {
      console.error('Error importing defaults:', error);
    }
  };

  return (
    <div className="min-h-screen" style={{ backgroundColor: 'var(--cg-bg-primary)' }}>
      {/* Header */}
      <div className="sticky top-0 z-40 border-b" style={{ borderColor: 'var(--cg-border)', backgroundColor: 'var(--cg-bg-secondary)' }}>
        <div className="max-w-7xl mx-auto px-4 py-6">
          <h1 className="text-3xl font-bold flex items-center gap-2" style={{ color: 'var(--cg-text-primary)' }}>
            ⚙️ Regulatory Intelligence Admin
          </h1>
          <p className="text-sm mt-2" style={{ color: 'var(--cg-text-secondary)' }}>
            Manage monitoring, alerts, webhooks, and view analytics
          </p>
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-4 py-8">
        {/* Tab Navigation */}
        <div className="flex gap-2 mb-8 border-b flex-wrap" style={{ borderColor: 'var(--cg-border)' }}>
          {[
            { id: 'monitoring', label: '🔍 Monitoring', icon: '📡' },
            { id: 'rules', label: '📋 Alert Rules', icon: '🔔' },
            { id: 'webhooks', label: '🔗 Webhooks', icon: '🪝' },
            { id: 'analytics', label: '📊 Analytics', icon: '📈' }
          ].map(tab => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`px-4 py-3 font-medium border-b-2 transition ${
                activeTab === tab.id
                  ? 'border-orange-500'
                  : 'border-transparent'
              }`}
              style={{
                color: activeTab === tab.id ? 'var(--cg-accent)' : 'var(--cg-text-secondary)'
              }}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {/* Monitoring Tab */}
        {activeTab === 'monitoring' && (
          <div className="space-y-6">
            {monitoringStatus && (
              <>
                {/* Status Summary */}
                <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                  <div className="p-6 rounded-lg border" style={{ borderColor: 'var(--cg-border)', backgroundColor: 'var(--cg-bg-secondary)' }}>
                    <p className="text-sm" style={{ color: 'var(--cg-text-secondary)' }}>Total Checks</p>
                    <p className="text-2xl font-bold" style={{ color: 'var(--cg-accent)' }}>
                      {monitoringStatus.stats.total_checks}
                    </p>
                  </div>
                  <div className="p-6 rounded-lg border" style={{ borderColor: 'var(--cg-border)', backgroundColor: 'var(--cg-bg-secondary)' }}>
                    <p className="text-sm" style={{ color: 'var(--cg-text-secondary)' }}>Updates Found</p>
                    <p className="text-2xl font-bold" style={{ color: 'var(--cg-accent)' }}>
                      {monitoringStatus.stats.total_updates_found}
                    </p>
                  </div>
                  <div className="p-6 rounded-lg border" style={{ borderColor: 'var(--cg-border)', backgroundColor: 'var(--cg-bg-secondary)' }}>
                    <p className="text-sm" style={{ color: 'var(--cg-text-secondary)' }}>Checks (24h)</p>
                    <p className="text-2xl font-bold" style={{ color: 'var(--cg-accent)' }}>
                      {monitoringStatus.stats.batch_checks_24h}
                    </p>
                  </div>
                  <div className="p-6 rounded-lg border" style={{ borderColor: 'var(--cg-border)', backgroundColor: 'var(--cg-bg-secondary)' }}>
                    <p className="text-sm" style={{ color: 'var(--cg-text-secondary)' }}>Due for Check</p>
                    <p className="text-2xl font-bold text-orange-600">
                      {monitoringStatus.sources_due_for_check}
                    </p>
                  </div>
                </div>

                {/* Sources Due for Check */}
                {monitoringStatus.sources_due_for_check > 0 && (
                  <div className="p-6 rounded-lg border" style={{ borderColor: 'var(--cg-border)', backgroundColor: 'var(--cg-bg-secondary)' }}>
                    <h3 className="text-lg font-bold mb-4" style={{ color: 'var(--cg-text-primary)' }}>
                      Sources Due for Check
                    </h3>
                    <div className="space-y-2 max-h-48 overflow-y-auto">
                      {monitoringStatus.sources_list.map((source, idx) => (
                        <div
                          key={idx}
                          className="p-3 rounded border flex justify-between items-center"
                          style={{ borderColor: 'var(--cg-border)', backgroundColor: 'var(--cg-bg-primary)' }}
                        >
                          <div>
                            <p className="font-medium" style={{ color: 'var(--cg-text-primary)' }}>
                              {source.name}
                            </p>
                            <p className="text-xs" style={{ color: 'var(--cg-text-secondary)' }}>
                              Overdue: {source.overdue_minutes} minutes
                            </p>
                          </div>
                          <button
                            onClick={() => handleCheckSource(source.source_id)}
                            className="px-3 py-1 rounded text-sm font-medium"
                            style={{
                              backgroundColor: 'var(--cg-accent)',
                              color: 'white'
                            }}
                          >
                            Check Now
                          </button>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Per-Source Stats */}
                <div className="p-6 rounded-lg border" style={{ borderColor: 'var(--cg-border)', backgroundColor: 'var(--cg-bg-secondary)' }}>
                  <h3 className="text-lg font-bold mb-4" style={{ color: 'var(--cg-text-primary)' }}>
                    Per-Source Statistics
                  </h3>
                  <div className="overflow-x-auto">
                    <table className="w-full text-sm">
                      <thead>
                        <tr style={{ borderColor: 'var(--cg-border)' }}>
                          <th className="text-left p-2" style={{ color: 'var(--cg-text-secondary)' }}>Source</th>
                          <th className="text-center p-2" style={{ color: 'var(--cg-text-secondary)' }}>Checks</th>
                          <th className="text-center p-2" style={{ color: 'var(--cg-text-secondary)' }}>Updates Found</th>
                          <th className="text-left p-2" style={{ color: 'var(--cg-text-secondary)' }}>Last Checked</th>
                        </tr>
                      </thead>
                      <tbody>
                        {monitoringStatus.stats.per_source_stats.map((stat, idx) => (
                          <tr key={idx} style={{ borderColor: 'var(--cg-border)' }} className="border-t">
                            <td className="p-2" style={{ color: 'var(--cg-text-primary)' }}>{stat._id}</td>
                            <td className="text-center p-2" style={{ color: 'var(--cg-text-secondary)' }}>{stat.checks}</td>
                            <td className="text-center p-2" style={{ color: 'var(--cg-text-secondary)' }}>{stat.total_updates}</td>
                            <td className="text-sm p-2" style={{ color: 'var(--cg-text-tertiary)' }}>
                              {new Date(stat.last_checked).toLocaleDateString()}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              </>
            )}
          </div>
        )}

        {/* Alert Rules Tab */}
        {activeTab === 'rules' && (
          <div className="space-y-6">
            {/* Create New Rule */}
            <div className="p-6 rounded-lg border" style={{ borderColor: 'var(--cg-border)', backgroundColor: 'var(--cg-bg-secondary)' }}>
              <h3 className="text-lg font-bold mb-4" style={{ color: 'var(--cg-text-primary)' }}>
                Create New Alert Rule
              </h3>
              <form onSubmit={handleCreateRule} className="space-y-4">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <input
                    type="text"
                    placeholder="Rule Name"
                    value={newRuleForm.name}
                    onChange={(e) => setNewRuleForm({ ...newRuleForm, name: e.target.value })}
                    className="px-3 py-2 rounded border"
                    style={{ borderColor: 'var(--cg-border)', backgroundColor: 'var(--cg-bg-primary)', color: 'var(--cg-text-primary)' }}
                    required
                  />
                  <input
                    type="text"
                    placeholder="Department"
                    value={newRuleForm.department}
                    onChange={(e) => setNewRuleForm({ ...newRuleForm, department: e.target.value })}
                    className="px-3 py-2 rounded border"
                    style={{ borderColor: 'var(--cg-border)', backgroundColor: 'var(--cg-bg-primary)', color: 'var(--cg-text-primary)' }}
                    required
                  />
                </div>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  <select
                    value={newRuleForm.update_type}
                    onChange={(e) => setNewRuleForm({ ...newRuleForm, update_type: e.target.value })}
                    className="px-3 py-2 rounded border"
                    style={{ borderColor: 'var(--cg-border)', backgroundColor: 'var(--cg-bg-primary)', color: 'var(--cg-text-primary)' }}
                  >
                    <option value="all">All Update Types</option>
                    <option value="reimbursement_policy">Reimbursement Policy</option>
                    <option value="compliance_regulation">Compliance Regulation</option>
                    <option value="medical_safety_update">Medical Safety</option>
                    <option value="clinical_guideline_update">Clinical Guideline</option>
                  </select>

                  <select
                    value={newRuleForm.severity_threshold}
                    onChange={(e) => setNewRuleForm({ ...newRuleForm, severity_threshold: e.target.value })}
                    className="px-3 py-2 rounded border"
                    style={{ borderColor: 'var(--cg-border)', backgroundColor: 'var(--cg-bg-primary)', color: 'var(--cg-text-primary)' }}
                  >
                    <option value="critical">Critical or Higher</option>
                    <option value="serious">Serious or Higher</option>
                    <option value="warning">Warning or Higher</option>
                    <option value="informational">All Levels</option>
                  </select>

                  <div className="flex gap-2">
                    <label className="flex items-center">
                      <input
                        type="checkbox"
                        checked={newRuleForm.channels.includes('email')}
                        onChange={(e) => {
                          const new_channels = e.target.checked
                            ? [...newRuleForm.channels, 'email']
                            : newRuleForm.channels.filter(c => c !== 'email');
                          setNewRuleForm({ ...newRuleForm, channels: new_channels });
                        }}
                        className="mr-2"
                      />
                      <span style={{ color: 'var(--cg-text-primary)' }}>Email</span>
                    </label>
                    <label className="flex items-center">
                      <input
                        type="checkbox"
                        checked={newRuleForm.channels.includes('sms')}
                        onChange={(e) => {
                          const new_channels = e.target.checked
                            ? [...newRuleForm.channels, 'sms']
                            : newRuleForm.channels.filter(c => c !== 'sms');
                          setNewRuleForm({ ...newRuleForm, channels: new_channels });
                        }}
                        className="mr-2"
                      />
                      <span style={{ color: 'var(--cg-text-primary)' }}>SMS</span>
                    </label>
                  </div>
                </div>

                <textarea
                  placeholder="Recipients (comma-separated emails/phone numbers)"
                  value={newRuleForm.recipients}
                  onChange={(e) => setNewRuleForm({ ...newRuleForm, recipients: e.target.value })}
                  className="w-full px-3 py-2 rounded border"
                  style={{ borderColor: 'var(--cg-border)', backgroundColor: 'var(--cg-bg-primary)', color: 'var(--cg-text-primary)' }}
                  rows="2"
                  required
                />

                <div className="flex gap-2">
                  <button
                    type="submit"
                    className="px-4 py-2 rounded font-medium text-white"
                    style={{ backgroundColor: 'var(--cg-accent)' }}
                  >
                    Create Rule
                  </button>
                  <button
                    type="button"
                    onClick={handleImportDefaults}
                    className="px-4 py-2 rounded border font-medium"
                    style={{ borderColor: 'var(--cg-border)', color: 'var(--cg-accent)' }}
                  >
                    Import Defaults
                  </button>
                </div>
              </form>
            </div>

            {/* Existing Rules */}
            <div className="p-6 rounded-lg border" style={{ borderColor: 'var(--cg-border)', backgroundColor: 'var(--cg-bg-secondary)' }}>
              <h3 className="text-lg font-bold mb-4" style={{ color: 'var(--cg-text-primary)' }}>
                Active Alert Rules ({alertRules.length})
              </h3>
              <div className="space-y-3 max-h-96 overflow-y-auto">
                {alertRules.map((rule, idx) => (
                  <div
                    key={idx}
                    className="p-4 rounded border"
                    style={{ borderColor: 'var(--cg-border)', backgroundColor: 'var(--cg-bg-primary)' }}
                  >
                    <div className="flex justify-between items-start mb-2">
                      <div>
                        <p className="font-bold" style={{ color: 'var(--cg-text-primary)' }}>
                          {rule.name}
                        </p>
                        <p className="text-sm" style={{ color: 'var(--cg-text-secondary)' }}>
                          Department: {rule.department}
                        </p>
                      </div>
                      <span className="text-xs px-2 py-1 rounded" style={{ backgroundColor: 'var(--cg-border)', color: 'var(--cg-text-secondary)' }}>
                        {rule.update_type}
                      </span>
                    </div>
                    <p className="text-sm mb-2" style={{ color: 'var(--cg-text-secondary)' }}>
                      Triggers on: {rule.severity_threshold.toUpperCase()} or higher
                    </p>
                    <p className="text-xs" style={{ color: 'var(--cg-text-tertiary)' }}>
                      Channels: {rule.channels.join(', ')} → {rule.recipients.slice(0, 50)}...
                    </p>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* Webhooks Tab */}
        {activeTab === 'webhooks' && (
          <div className="space-y-6">
            {/* Register New Webhook */}
            <div className="p-6 rounded-lg border" style={{ borderColor: 'var(--cg-border)', backgroundColor: 'var(--cg-bg-secondary)' }}>
              <h3 className="text-lg font-bold mb-4" style={{ color: 'var(--cg-text-primary)' }}>
                Register New Webhook
              </h3>
              <form onSubmit={handleCreateWebhook} className="space-y-4">
                <input
                  type="url"
                  placeholder="Webhook URL"
                  value={newWebhook.url}
                  onChange={(e) => setNewWebhook({ ...newWebhook, url: e.target.value })}
                  className="w-full px-3 py-2 rounded border"
                  style={{ borderColor: 'var(--cg-border)', backgroundColor: 'var(--cg-bg-primary)', color: 'var(--cg-text-primary)' }}
                  required
                />
                <textarea
                  placeholder="Description (optional)"
                  value={newWebhook.description}
                  onChange={(e) => setNewWebhook({ ...newWebhook, description: e.target.value })}
                  className="w-full px-3 py-2 rounded border"
                  style={{ borderColor: 'var(--cg-border)', backgroundColor: 'var(--cg-bg-primary)', color: 'var(--cg-text-primary)' }}
                  rows="2"
                />
                <button
                  type="submit"
                  className="px-4 py-2 rounded font-medium text-white"
                  style={{ backgroundColor: 'var(--cg-accent)' }}
                >
                  Register Webhook
                </button>
              </form>
            </div>

            {/* Registered Webhooks */}
            <div className="p-6 rounded-lg border" style={{ borderColor: 'var(--cg-border)', backgroundColor: 'var(--cg-bg-secondary)' }}>
              <h3 className="text-lg font-bold mb-4" style={{ color: 'var(--cg-text-primary)' }}>
                Active Webhooks ({webhooks.length})
              </h3>
              <div className="space-y-3">
                {webhooks.map((webhook, idx) => (
                  <div
                    key={idx}
                    className="p-4 rounded border"
                    style={{ borderColor: 'var(--cg-border)', backgroundColor: 'var(--cg-bg-primary)' }}
                  >
                    <p className="font-mono text-sm mb-2" style={{ color: 'var(--cg-accent)' }}>
                      {webhook.url}
                    </p>
                    <p className="text-sm" style={{ color: 'var(--cg-text-secondary)' }}>
                      {webhook.description}
                    </p>
                    <p className="text-xs mt-2" style={{ color: 'var(--cg-text-tertiary)' }}>
                      Success: {webhook.success_count} | Failures: {webhook.failure_count}
                    </p>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* Analytics Tab */}
        {activeTab === 'analytics' && analytics && (
          <div className="space-y-6">
            {/* Compliance Scorecard */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="p-6 rounded-lg border" style={{ borderColor: 'var(--cg-border)', backgroundColor: 'var(--cg-bg-secondary)' }}>
                <p className="text-sm" style={{ color: 'var(--cg-text-secondary)' }}>Critical Compliance Alerts</p>
                <p className="text-3xl font-bold text-red-600">
                  {analytics.compliance_scorecard.critical_compliance_alerts}
                </p>
              </div>
              <div className="p-6 rounded-lg border" style={{ borderColor: 'var(--cg-border)', backgroundColor: 'var(--cg-bg-secondary)' }}>
                <p className="text-sm" style={{ color: 'var(--cg-text-secondary)' }}>Critical Safety Alerts</p>
                <p className="text-3xl font-bold text-orange-600">
                  {analytics.compliance_scorecard.critical_safety_alerts}
                </p>
              </div>
              <div className="p-6 rounded-lg border" style={{ borderColor: 'var(--cg-border)', backgroundColor: 'var(--cg-bg-secondary)' }}>
                <p className="text-sm" style={{ color: 'var(--cg-text-secondary)' }}>Updates with Actions</p>
                <p className="text-3xl font-bold" style={{ color: 'var(--cg-accent)' }}>
                  {analytics.compliance_scorecard.action_coverage}
                </p>
              </div>
            </div>

            {/* Trending Topics */}
            <div className="p-6 rounded-lg border" style={{ borderColor: 'var(--cg-border)', backgroundColor: 'var(--cg-bg-secondary)' }}>
              <h3 className="text-lg font-bold mb-4" style={{ color: 'var(--cg-text-primary)' }}>
                Trending Topics (Last 30 Days)
              </h3>
              <div className="space-y-2">
                {analytics.trending_topics.trending_keywords.slice(0, 10).map((item, idx) => (
                  <div key={idx} className="flex justify-between items-center">
                    <span style={{ color: 'var(--cg-text-primary)' }}>{item.keyword}</span>
                    <div className="flex items-center gap-2">
                      <div className="w-32 h-2 rounded"
                        style={{
                          backgroundColor: 'var(--cg-border)',
                          position: 'relative'
                        }}
                      >
                        <div
                          style={{
                            position: 'absolute',
                            height: '100%',
                            backgroundColor: 'var(--cg-accent)',
                            borderRadius: '2px',
                            width: `${(item.mentions / 10) * 100}%`
                          }}
                        />
                      </div>
                      <span style={{ color: 'var(--cg-text-secondary)', minWidth: '30px' }}>
                        {item.mentions}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Department Impact */}
            <div className="p-6 rounded-lg border" style={{ borderColor: 'var(--cg-border)', backgroundColor: 'var(--cg-bg-secondary)' }}>
              <h3 className="text-lg font-bold mb-4" style={{ color: 'var(--cg-text-primary)' }}>
                Department Impact
              </h3>
              <div className="space-y-3">
                {analytics.department_impact.departments.slice(0, 5).map((dept, idx) => (
                  <div key={idx} className="p-3 rounded" style={{ backgroundColor: 'var(--cg-bg-primary)' }}>
                    <div className="flex justify-between items-center mb-2">
                      <span style={{ color: 'var(--cg-text-primary)' }}>{dept.department}</span>
                      <span className="font-bold" style={{ color: 'var(--cg-accent)' }}>
                        {dept.total_updates} updates
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default RegulatoryAdmin;
