import { useState, useEffect } from 'react'
import { adminAPI } from '../../services/api'
import './AuditLogsViewer.css'

function AuditLogsViewer() {
  const [logs, setLogs] = useState([])
  const [chainStatus, setChainStatus] = useState(null)
  const [loading, setLoading] = useState(true)
  const [verifying, setVerifying] = useState(false)

  useEffect(() => {
    loadData()
  }, [])

  const loadData = async () => {
    setLoading(true)
    try {
      const [logsRes, chainRes] = await Promise.all([
        adminAPI.getAuditLogs(100),
        adminAPI.verifyAuditChain(),
      ])
      setLogs(logsRes.data.logs || [])
      setChainStatus(chainRes.data)
    } catch (error) {
      console.error('Failed to load audit data:', error)
    } finally {
      setLoading(false)
    }
  }

  const handleVerify = async () => {
    setVerifying(true)
    try {
      const res = await adminAPI.verifyAuditChain()
      setChainStatus(res.data)
    } catch (error) {
      setChainStatus({ valid: false, message: 'Verification failed' })
    } finally {
      setVerifying(false)
    }
  }

  if (loading) return <div className="audit-loading">Loading audit logs...</div>

  return (
    <div className="audit-logs-viewer">
      <div className="audit-header">
        <h2>Audit Logs</h2>
        <p>Tamper-proof audit trail with hash chaining. Each entry links to the previous.</p>
      </div>

      <div className="chain-status-card card">
        <div className="chain-status-header">
          <h3>Audit Chain Integrity</h3>
          <button onClick={handleVerify} className="btn btn-secondary" disabled={verifying}>
            {verifying ? <span className="loading"></span> : 'Verify Chain'}
          </button>
        </div>
        {chainStatus && (
          <div className={`chain-status-result ${chainStatus.valid ? 'valid' : 'invalid'}`}>
            <span className="status-icon">{chainStatus.valid ? '✓' : '✗'}</span>
            <div>
              <strong>Status: {chainStatus.status || (chainStatus.valid ? 'Valid' : 'Corrupted')}</strong>
              <p>{chainStatus.message}</p>
            </div>
          </div>
        )}
      </div>

      <div className="logs-table-container card">
        <table className="audit-logs-table">
          <thead>
            <tr>
              <th>Timestamp</th>
              <th>Action Type</th>
              <th>User Role</th>
              <th>Related User</th>
              <th>Transaction ID</th>
            </tr>
          </thead>
          <tbody>
            {logs.length === 0 ? (
              <tr>
                <td colSpan="5" className="empty-state">No audit logs yet.</td>
              </tr>
            ) : (
              logs.map((log) => (
                <tr key={log.transaction_id}>
                  <td>{log.timestamp ? new Date(log.timestamp).toLocaleString() : '—'}</td>
                  <td><span className="action-type">{log.action_type}</span></td>
                  <td>{log.user_role || '—'}</td>
                  <td>{log.related_user_id || '—'}</td>
                  <td className="tx-id">{String(log.transaction_id).slice(0, 16)}...</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}

export default AuditLogsViewer
