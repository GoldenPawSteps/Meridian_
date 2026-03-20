import uuid
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from database import engine, get_db, Base
from models import User, Statement, LimitOrder, Position, Trade
from schemas import (
    UserCreate, UserResponse, UserDetailResponse, PositionResponse,
    StatementCreate, StatementResponse, StatementResolve,
    LimitOrderCreate, LimitOrderResponse,
    MarketOrderCreate, TradeResponse,
    OrderBookResponse, StatementDetailResponse,
    IntegrityResponse
)
from matching_engine import execute_market_order

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Prediction Market API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Users ---

@app.post("/users", response_model=UserResponse)
def create_user(body: UserCreate, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.username == body.username).first()
    if existing:
        raise HTTPException(status_code=400, detail="Username already taken")
    user = User(id=str(uuid.uuid4()), username=body.username, balance=0.0)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

@app.get("/users", response_model=list[UserResponse])
def list_users(db: Session = Depends(get_db)):
    return db.query(User).all()

@app.get("/users/{user_id}", response_model=UserDetailResponse)
def get_user(user_id: str, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    positions = db.query(Position).filter(Position.user_id == user_id).all()
    return UserDetailResponse(
        id=user.id,
        username=user.username,
        balance=user.balance,
        positions=[PositionResponse(statement_id=p.statement_id, shares=p.shares) for p in positions]
    )

# --- Statements ---

@app.post("/statements", response_model=StatementResponse)
def create_statement(body: StatementCreate, db: Session = Depends(get_db)):
    creator = db.query(User).filter(User.id == body.creator_id).first()
    if not creator:
        raise HTTPException(status_code=404, detail="Creator user not found")
    stmt = Statement(
        id=str(uuid.uuid4()),
        creator_id=body.creator_id,
        description=body.description,
        resolved=False,
        outcome=None
    )
    db.add(stmt)
    db.commit()
    db.refresh(stmt)
    return stmt

@app.get("/statements", response_model=list[StatementResponse])
def list_statements(db: Session = Depends(get_db)):
    return db.query(Statement).all()

@app.get("/statements/{statement_id}", response_model=StatementDetailResponse)
def get_statement(statement_id: str, db: Session = Depends(get_db)):
    stmt = db.query(Statement).filter(Statement.id == statement_id).first()
    if not stmt:
        raise HTTPException(status_code=404, detail="Statement not found")
    buy_orders = db.query(LimitOrder).filter(
        LimitOrder.statement_id == statement_id,
        LimitOrder.amount > 0
    ).order_by(LimitOrder.price.desc()).all()
    sell_orders = db.query(LimitOrder).filter(
        LimitOrder.statement_id == statement_id,
        LimitOrder.amount < 0
    ).order_by(LimitOrder.price.asc()).all()
    trades = db.query(Trade).filter(Trade.statement_id == statement_id).order_by(Trade.executed_at.desc()).all()
    return StatementDetailResponse(
        id=stmt.id,
        creator_id=stmt.creator_id,
        description=stmt.description,
        resolved=stmt.resolved,
        outcome=stmt.outcome,
        order_book=OrderBookResponse(
            buy_orders=[LimitOrderResponse.model_validate(o) for o in buy_orders],
            sell_orders=[LimitOrderResponse.model_validate(o) for o in sell_orders]
        ),
        trades=[TradeResponse.model_validate(t) for t in trades]
    )

@app.post("/statements/{statement_id}/resolve", response_model=StatementResponse)
def resolve_statement(statement_id: str, body: StatementResolve, db: Session = Depends(get_db)):
    stmt = db.query(Statement).filter(Statement.id == statement_id).first()
    if not stmt:
        raise HTTPException(status_code=404, detail="Statement not found")
    if stmt.resolved:
        raise HTTPException(status_code=400, detail="Statement already resolved")
    if stmt.creator_id != body.creator_id:
        raise HTTPException(status_code=403, detail="Only the creator can resolve this statement")

    # Pay out positions: balance += shares × outcome (1 if true, 0 if false)
    outcome_multiplier = 1.0 if body.outcome else 0.0
    if outcome_multiplier != 0.0:
        positions = db.query(Position).filter(Position.statement_id == statement_id).all()
        for pos in positions:
            user = db.query(User).filter(User.id == pos.user_id).first()
            if user:
                user.balance += pos.shares * outcome_multiplier

    # Cancel all open limit orders
    db.query(LimitOrder).filter(LimitOrder.statement_id == statement_id).delete()

    # Clear all positions
    db.query(Position).filter(Position.statement_id == statement_id).delete()

    stmt.resolved = True
    stmt.outcome = body.outcome
    db.commit()
    db.refresh(stmt)
    return stmt

# --- Limit Orders ---

@app.post("/statements/{statement_id}/limit_order", response_model=LimitOrderResponse)
def place_limit_order(statement_id: str, body: LimitOrderCreate, db: Session = Depends(get_db)):
    stmt = db.query(Statement).filter(Statement.id == statement_id).first()
    if not stmt:
        raise HTTPException(status_code=404, detail="Statement not found")
    if stmt.resolved:
        raise HTTPException(status_code=400, detail="Statement is resolved, trading closed")
    user = db.query(User).filter(User.id == body.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    order = LimitOrder(
        id=str(uuid.uuid4()),
        statement_id=statement_id,
        user_id=body.user_id,
        amount=body.amount,
        price=body.price
    )
    db.add(order)
    db.commit()
    db.refresh(order)
    return order

@app.delete("/statements/{statement_id}/limit_order/{order_id}")
def cancel_limit_order(statement_id: str, order_id: str, db: Session = Depends(get_db)):
    order = db.query(LimitOrder).filter(
        LimitOrder.id == order_id,
        LimitOrder.statement_id == statement_id
    ).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    db.delete(order)
    db.commit()
    return {"message": "Order cancelled"}

# --- Market Orders ---

@app.post("/statements/{statement_id}/market_order", response_model=list[TradeResponse])
def place_market_order(statement_id: str, body: MarketOrderCreate, db: Session = Depends(get_db)):
    stmt = db.query(Statement).filter(Statement.id == statement_id).first()
    if not stmt:
        raise HTTPException(status_code=404, detail="Statement not found")
    if stmt.resolved:
        raise HTTPException(status_code=400, detail="Statement is resolved, trading closed")
    user = db.query(User).filter(User.id == body.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    trades = execute_market_order(db, statement_id, body.user_id, body.amount)
    return [TradeResponse.model_validate(t) for t in trades]

# --- Trades ---

@app.get("/statements/{statement_id}/trades", response_model=list[TradeResponse])
def get_trades(statement_id: str, db: Session = Depends(get_db)):
    trades = db.query(Trade).filter(Trade.statement_id == statement_id).order_by(Trade.executed_at.desc()).all()
    return trades

# --- Integrity ---

@app.get("/integrity", response_model=IntegrityResponse)
def check_integrity(db: Session = Depends(get_db)):
    users = db.query(User).all()
    balance_sum = sum(u.balance for u in users)
    if abs(balance_sum) < 1e-9:
        return IntegrityResponse(
            status="pass",
            balance_sum=balance_sum,
            message="System integrity check passed: sum of all balances is 0"
        )
    else:
        return IntegrityResponse(
            status="fail",
            balance_sum=balance_sum,
            message=f"System integrity check FAILED: sum of all balances is {balance_sum}"
        )
