import { useState, useEffect, useCallback } from 'react'
import { statementsApi, usersApi, Statement, User } from '../api'

interface Props {
  onSelect: (id: string) => void
}

export default function StatementList({ onSelect }: Props) {
  const [statements, setStatements] = useState<Statement[]>([])
  const [users, setUsers] = useState<User[]>([])
  const [creatorId, setCreatorId] = useState('')
  const [description, setDescription] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)

  const fetchData = useCallback(async () => {
    const [stmtsRes, usersRes] = await Promise.all([statementsApi.list(), usersApi.list()])
    setStatements(stmtsRes.data)
    setUsers(usersRes.data)
    if (usersRes.data.length > 0 && !creatorId) {
      setCreatorId(usersRes.data[0].id)
    }
  }, [creatorId])

  useEffect(() => { fetchData() }, [fetchData])

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!description.trim() || !creatorId) return
    setLoading(true)
    setError(null)
    try {
      await statementsApi.create(creatorId, description.trim())
      setDescription('')
      await fetchData()
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Failed to create statement'
      setError(msg)
    } finally {
      setLoading(false)
    }
  }

  const getUserName = (id: string) => users.find(u => u.id === id)?.username ?? id.slice(0, 8)

  return (
    <div className="panel">
      <h2>Statements</h2>
      <form onSubmit={handleCreate} className="form-col">
        <div className="form-row">
          <select value={creatorId} onChange={e => setCreatorId(e.target.value)} className="input">
            <option value="">Select creator...</option>
            {users.map(u => <option key={u.id} value={u.id}>{u.username}</option>)}
          </select>
          <input
            type="text"
            value={description}
            onChange={e => setDescription(e.target.value)}
            placeholder="Statement description"
            className="input flex-1"
          />
          <button type="submit" disabled={loading} className="btn btn-primary">
            {loading ? 'Creating...' : 'Create'}
          </button>
        </div>
      </form>
      {error && <div className="error">{error}</div>}

      <div className="statement-list">
        {statements.map(s => (
          <div key={s.id} className={`statement-card ${s.resolved ? 'resolved' : ''}`} onClick={() => onSelect(s.id)}>
            <div className="statement-desc">{s.description}</div>
            <div className="statement-meta">
              <span>Creator: {getUserName(s.creator_id)}</span>
              <span className={`badge ${s.resolved ? 'badge-resolved' : 'badge-open'}`}>
                {s.resolved ? `Resolved: ${s.outcome ? 'TRUE' : 'FALSE'}` : 'Open'}
              </span>
            </div>
          </div>
        ))}
        {statements.length === 0 && <div className="empty">No statements yet</div>}
      </div>
    </div>
  )
}
