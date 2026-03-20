import axios from 'axios'

const BASE_URL = 'http://localhost:8000'

const api = axios.create({ baseURL: BASE_URL })

export interface User {
  id: string
  username: string
  balance: number
}

export interface Position {
  statement_id: string
  shares: number
}

export interface UserDetail extends User {
  positions: Position[]
}

export interface Statement {
  id: string
  creator_id: string
  description: string
  resolved: boolean
  outcome: boolean | null
}

export interface LimitOrder {
  id: string
  statement_id: string
  user_id: string
  amount: number
  price: number
  created_at: string
}

export interface Trade {
  id: string
  statement_id: string
  buyer_id: string
  seller_id: string
  amount: number
  price: number
  executed_at: string
}

export interface OrderBook {
  buy_orders: LimitOrder[]
  sell_orders: LimitOrder[]
}

export interface StatementDetail extends Statement {
  order_book: OrderBook
  trades: Trade[]
}

export interface IntegrityResult {
  status: string
  balance_sum: number
  message: string
}

export const usersApi = {
  create: (username: string) => api.post<User>('/users', { username }),
  list: () => api.get<User[]>('/users'),
  get: (id: string) => api.get<UserDetail>(`/users/${id}`),
}

export const statementsApi = {
  create: (creator_id: string, description: string) =>
    api.post<Statement>('/statements', { creator_id, description }),
  list: () => api.get<Statement[]>('/statements'),
  get: (id: string) => api.get<StatementDetail>(`/statements/${id}`),
  resolve: (id: string, creator_id: string, outcome: boolean) =>
    api.post<Statement>(`/statements/${id}/resolve`, { creator_id, outcome }),
}

export const ordersApi = {
  placeLimitOrder: (statement_id: string, user_id: string, amount: number, price: number) =>
    api.post<LimitOrder>(`/statements/${statement_id}/limit_order`, { user_id, amount, price }),
  cancelLimitOrder: (statement_id: string, order_id: string) =>
    api.delete(`/statements/${statement_id}/limit_order/${order_id}`),
  placeMarketOrder: (statement_id: string, user_id: string, amount: number) =>
    api.post<Trade[]>(`/statements/${statement_id}/market_order`, { user_id, amount }),
}

export const integrityApi = {
  check: () => api.get<IntegrityResult>('/integrity'),
}
