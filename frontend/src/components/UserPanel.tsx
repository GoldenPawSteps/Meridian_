import { useState, useEffect, useCallback } from 'react'
import { usersApi, User } from '../api'

export default function UserPanel() {
  const [users, setUsers] = useState<User[]>([])
  const [username, setUsername] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)

  const fetchUsers = useCallback(async () => {
    const { data } = await usersApi.list()
    setUsers(data)
  }, [])

  useEffect(() => { fetchUsers() }, [fetchUsers])

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!username.trim()) return
    setLoading(true)
    setError(null)
    try {
      await usersApi.create(username.trim())
      setUsername('')
      await fetchUsers()
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Failed to create user'
      setError(msg)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="panel">
      <h2>Users</h2>
      <form onSubmit={handleCreate} className="form-row">
        <input
          type="text"
          value={username}
          onChange={e => setUsername(e.target.value)}
          placeholder="Username"
          className="input"
        />
        <button type="submit" disabled={loading} className="btn btn-primary">
          {loading ? 'Creating...' : 'Create User'}
        </button>
      </form>
      {error && <div className="error">{error}</div>}

      <table className="table">
        <thead>
          <tr>
            <th>Username</th>
            <th>Balance</th>
            <th>ID</th>
          </tr>
        </thead>
        <tbody>
          {users.map(u => (
            <tr key={u.id}>
              <td>{u.username}</td>
              <td className={u.balance >= 0 ? 'positive' : 'negative'}>{u.balance.toFixed(4)}</td>
              <td className="mono">{u.id.slice(0, 8)}...</td>
            </tr>
          ))}
          {users.length === 0 && (
            <tr><td colSpan={3} className="empty">No users yet</td></tr>
          )}
        </tbody>
      </table>
    </div>
  )
}
