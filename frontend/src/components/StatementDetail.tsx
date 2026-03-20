import { useState, useEffect, useCallback } from 'react'
import { statementsApi, ordersApi, usersApi, StatementDetail as StatementDetailType, User } from '../api'

interface Props {
  statementId: string
}

export default function StatementDetail({ statementId }: Props) {
  const [detail, setDetail] = useState<StatementDetailType | null>(null)
  const [users, setUsers] = useState<User[]>([])
  const [error, setError] = useState<string | null>(null)

  // Limit order form
  const [loUserId, setLoUserId] = useState('')
  const [loAmount, setLoAmount] = useState('')
  const [loPrice, setLoPrice] = useState('')

  // Market order form
  const [moUserId, setMoUserId] = useState('')
  const [moAmount, setMoAmount] = useState('')

  // Resolve form
  const [resolveOutcome, setResolveOutcome] = useState<boolean>(true)

  const fetchDetail = useCallback(async () => {
    const [detailRes, usersRes] = await Promise.all([
      statementsApi.get(statementId),
      usersApi.list()
    ])
    setDetail(detailRes.data)
    setUsers(usersRes.data)
    if (usersRes.data.length > 0) {
      if (!loUserId) setLoUserId(usersRes.data[0].id)
      if (!moUserId) setMoUserId(usersRes.data[0].id)
    }
  }, [statementId, loUserId, moUserId])

  useEffect(() => { fetchDetail() }, [statementId]) // eslint-disable-line react-hooks/exhaustive-deps

  const handleLimitOrder = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    try {
      await ordersApi.placeLimitOrder(statementId, loUserId, parseFloat(loAmount), parseFloat(loPrice))
      setLoAmount('')
      setLoPrice('')
      await fetchDetail()
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Failed to place limit order'
      setError(msg)
    }
  }

  const handleMarketOrder = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    try {
      await ordersApi.placeMarketOrder(statementId, moUserId, parseFloat(moAmount))
      setMoAmount('')
      await fetchDetail()
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Failed to place market order'
      setError(msg)
    }
  }

  const handleCancelOrder = async (orderId: string) => {
    try {
      await ordersApi.cancelLimitOrder(statementId, orderId)
      await fetchDetail()
    } catch {
      setError('Failed to cancel order')
    }
  }

  const handleResolve = async () => {
    if (!detail) return
    setError(null)
    try {
      await statementsApi.resolve(statementId, detail.creator_id, resolveOutcome)
      await fetchDetail()
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Failed to resolve'
      setError(msg)
    }
  }

  const getUserName = (id: string) => users.find(u => u.id === id)?.username ?? id.slice(0, 8)

  if (!detail) return <div className="loading">Loading...</div>

  return (
    <div className="panel">
      <h2>{detail.description}</h2>
      <div className="statement-meta">
        <span>Creator: {getUserName(detail.creator_id)}</span>
        <span className={`badge ${detail.resolved ? 'badge-resolved' : 'badge-open'}`}>
          {detail.resolved ? `Resolved: ${detail.outcome ? 'TRUE' : 'FALSE'}` : 'Open'}
        </span>
      </div>

      {error && <div className="error">{error}</div>}

      <div className="detail-grid">
        {/* Order Book */}
        <div className="order-book">
          <h3>Order Book</h3>
          <div className="ob-columns">
            <div className="ob-col">
              <h4>Buy Orders</h4>
              {detail.order_book.buy_orders.map(o => (
                <div key={o.id} className="ob-row buy">
                  <span>{o.amount.toFixed(2)} @ {o.price.toFixed(3)}</span>
                  <span className="ob-user">{getUserName(o.user_id)}</span>
                  <button className="btn-sm" onClick={() => handleCancelOrder(o.id)}>✕</button>
                </div>
              ))}
              {detail.order_book.buy_orders.length === 0 && <div className="empty">No buy orders</div>}
            </div>
            <div className="ob-col">
              <h4>Sell Orders</h4>
              {detail.order_book.sell_orders.map(o => (
                <div key={o.id} className="ob-row sell">
                  <span>{Math.abs(o.amount).toFixed(2)} @ {o.price.toFixed(3)}</span>
                  <span className="ob-user">{getUserName(o.user_id)}</span>
                  <button className="btn-sm" onClick={() => handleCancelOrder(o.id)}>✕</button>
                </div>
              ))}
              {detail.order_book.sell_orders.length === 0 && <div className="empty">No sell orders</div>}
            </div>
          </div>
        </div>

        {/* Trading */}
        {!detail.resolved && (
          <div className="trading-panel">
            <h3>Place Orders</h3>
            <form onSubmit={handleLimitOrder} className="order-form">
              <h4>Limit Order</h4>
              <select value={loUserId} onChange={e => setLoUserId(e.target.value)} className="input">
                {users.map(u => <option key={u.id} value={u.id}>{u.username}</option>)}
              </select>
              <input
                type="number"
                value={loAmount}
                onChange={e => setLoAmount(e.target.value)}
                placeholder="Amount (+buy/-sell)"
                className="input"
                step="any"
              />
              <input
                type="number"
                value={loPrice}
                onChange={e => setLoPrice(e.target.value)}
                placeholder="Price (0-1)"
                className="input"
                min="0" max="1" step="0.01"
              />
              <button type="submit" className="btn btn-secondary">Place Limit Order</button>
            </form>

            <form onSubmit={handleMarketOrder} className="order-form">
              <h4>Market Order</h4>
              <select value={moUserId} onChange={e => setMoUserId(e.target.value)} className="input">
                {users.map(u => <option key={u.id} value={u.id}>{u.username}</option>)}
              </select>
              <input
                type="number"
                value={moAmount}
                onChange={e => setMoAmount(e.target.value)}
                placeholder="Amount (+buy/-sell)"
                className="input"
                step="any"
              />
              <button type="submit" className="btn btn-secondary">Execute Market Order</button>
            </form>

            <div className="resolve-section">
              <h4>Resolve Statement</h4>
              <div className="form-row">
                <label>
                  <input type="radio" checked={resolveOutcome} onChange={() => setResolveOutcome(true)} /> True
                </label>
                <label>
                  <input type="radio" checked={!resolveOutcome} onChange={() => setResolveOutcome(false)} /> False
                </label>
                <button onClick={handleResolve} className="btn btn-danger">Resolve</button>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Trade History */}
      <div className="trade-history">
        <h3>Trade History</h3>
        <table className="table">
          <thead>
            <tr>
              <th>Buyer</th>
              <th>Seller</th>
              <th>Amount</th>
              <th>Price</th>
              <th>Time</th>
            </tr>
          </thead>
          <tbody>
            {detail.trades.map(t => (
              <tr key={t.id}>
                <td>{getUserName(t.buyer_id)}</td>
                <td>{getUserName(t.seller_id)}</td>
                <td>{t.amount.toFixed(4)}</td>
                <td>{t.price.toFixed(4)}</td>
                <td>{new Date(t.executed_at).toLocaleString()}</td>
              </tr>
            ))}
            {detail.trades.length === 0 && (
              <tr><td colSpan={5} className="empty">No trades yet</td></tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}
