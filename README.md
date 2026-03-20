# Meridian

A full-stack **Prediction Market Platform** where users create statements, trade YES/NO shares via limit and market orders, and resolve outcomes.

---

## Architecture

| Layer    | Technology                        |
|----------|-----------------------------------|
| Backend  | Python · FastAPI · SQLAlchemy · SQLite |
| Frontend | React 18 · TypeScript · Vite · Axios   |

---

## Quick Start

### Backend

```bash
cd backend
pip install -r requirements.txt
python main.py          # starts on http://localhost:8000
```

Interactive API docs: http://localhost:8000/docs

#### Run tests

```bash
cd backend
pytest tests/ -v
```

### Frontend

```bash
cd frontend
npm install
npm run dev             # starts on http://localhost:5173
```

#### Production build

```bash
npm run build           # output in frontend/dist/
```

---

## Features

- **Users** – create users, track balances and share positions
- **Statements** – create prediction statements, resolve TRUE/FALSE
- **Limit Orders** – place and cancel resting buy/sell limit orders
- **Market Orders** – execute against the best available limit orders
- **Order Book** – live view of buy/sell queues per statement
- **Trade History** – full record of matched trades
- **Integrity Check** – verify sum of all balances equals zero (conservation of value)

---

## Project Structure

```
backend/
  requirements.txt       Python dependencies
  database.py            SQLAlchemy engine + session factory
  models.py              ORM models: User, Statement, LimitOrder, Position, Trade
  schemas.py             Pydantic request/response schemas
  matching_engine.py     Market-order matching logic
  api.py                 FastAPI routes
  main.py                Uvicorn entry point
  tests/
    test_matching.py     Pytest integration tests

frontend/
  src/
    api.ts               Typed Axios client
    App.tsx              Tab navigation shell
    components/
      UserPanel.tsx      Create users, view balances
      StatementList.tsx  Browse and create statements
      StatementDetail.tsx Order book, trading forms, trade history
```

---

## API Reference

| Method | Path | Description |
|--------|------|-------------|
| POST | `/users` | Create user |
| GET | `/users` | List users |
| GET | `/users/{id}` | User detail + positions |
| POST | `/statements` | Create statement |
| GET | `/statements` | List statements |
| GET | `/statements/{id}` | Statement detail + order book + trades |
| POST | `/statements/{id}/resolve` | Resolve statement (creator only) |
| POST | `/statements/{id}/limit_order` | Place limit order |
| DELETE | `/statements/{id}/limit_order/{oid}` | Cancel limit order |
| POST | `/statements/{id}/market_order` | Execute market order |
| GET | `/statements/{id}/trades` | Trade history |
| GET | `/integrity` | System integrity check |
