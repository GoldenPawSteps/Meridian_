import { useState } from 'react'
import UserPanel from './components/UserPanel'
import StatementList from './components/StatementList'
import StatementDetail from './components/StatementDetail'
import { integrityApi, IntegrityResult } from './api'

type Tab = 'users' | 'statements' | 'integrity'

export default function App() {
  const [activeTab, setActiveTab] = useState<Tab>('users')
  const [selectedStatementId, setSelectedStatementId] = useState<string | null>(null)
  const [integrity, setIntegrity] = useState<IntegrityResult | null>(null)
  const [integrityLoading, setIntegrityLoading] = useState(false)

  const checkIntegrity = async () => {
    setIntegrityLoading(true)
    try {
      const { data } = await integrityApi.check()
      setIntegrity(data)
    } catch {
      setIntegrity({ status: 'error', balance_sum: 0, message: 'Failed to reach server' })
    } finally {
      setIntegrityLoading(false)
    }
  }

  return (
    <div className="app">
      <header className="app-header">
        <h1>Meridian</h1>
        <p className="subtitle">Prediction Market Platform</p>
      </header>

      <nav className="tab-nav">
        <button
          className={activeTab === 'users' ? 'tab active' : 'tab'}
          onClick={() => { setActiveTab('users'); setSelectedStatementId(null) }}
        >Users</button>
        <button
          className={activeTab === 'statements' ? 'tab active' : 'tab'}
          onClick={() => { setActiveTab('statements'); setSelectedStatementId(null) }}
        >Statements</button>
        <button
          className={activeTab === 'integrity' ? 'tab active' : 'tab'}
          onClick={() => setActiveTab('integrity')}
        >Integrity</button>
      </nav>

      <main className="app-main">
        {activeTab === 'users' && <UserPanel />}

        {activeTab === 'statements' && !selectedStatementId && (
          <StatementList onSelect={(id) => setSelectedStatementId(id)} />
        )}

        {activeTab === 'statements' && selectedStatementId && (
          <div>
            <button className="back-btn" onClick={() => setSelectedStatementId(null)}>← Back to Statements</button>
            <StatementDetail statementId={selectedStatementId} />
          </div>
        )}

        {activeTab === 'integrity' && (
          <div className="integrity-panel">
            <h2>System Integrity</h2>
            <p>Verify that the sum of all user balances equals zero (conservation of value in trading).</p>
            <button onClick={checkIntegrity} disabled={integrityLoading} className="btn btn-primary">
              {integrityLoading ? 'Checking...' : 'Run Integrity Check'}
            </button>
            {integrity && (
              <div className={`integrity-result ${integrity.status}`}>
                <div className="integrity-status">{integrity.status.toUpperCase()}</div>
                <div className="integrity-message">{integrity.message}</div>
                <div className="integrity-sum">Balance Sum: {integrity.balance_sum.toFixed(10)}</div>
              </div>
            )}
          </div>
        )}
      </main>
    </div>
  )
}
