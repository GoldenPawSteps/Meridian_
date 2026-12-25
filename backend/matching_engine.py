from sqlalchemy.orm import Session
from models import LimitOrder, Position, Trade, User, Statement
import uuid
from datetime import datetime

def _get_or_create_position(db: Session, user_id: str, statement_id: str) -> Position:
    pos = db.query(Position).filter(
        Position.user_id == user_id,
        Position.statement_id == statement_id
    ).first()
    if pos is None:
        pos = Position(user_id=user_id, statement_id=statement_id, shares=0.0)
        db.add(pos)
        db.flush()
    return pos

def execute_market_order(db: Session, statement_id: str, user_id: str, amount: float) -> list:
    """
    Execute a market order.
    amount > 0: buy (market order is the buyer)
    amount < 0: sell (market order is the seller)
    Returns list of Trade objects created.
    """
    trades = []
    remaining = amount  # remaining amount of market order to fill

    while abs(remaining) > 1e-9:
        if remaining > 0:
            # buyer: find sell limit orders (negative amounts), pick lowest price
            matching_order = (
                db.query(LimitOrder)
                .filter(
                    LimitOrder.statement_id == statement_id,
                    LimitOrder.amount < 0,
                    LimitOrder.user_id != user_id
                )
                .order_by(LimitOrder.price.asc())
                .first()
            )
        else:
            # seller: find buy limit orders (positive amounts), pick highest price
            matching_order = (
                db.query(LimitOrder)
                .filter(
                    LimitOrder.statement_id == statement_id,
                    LimitOrder.amount > 0,
                    LimitOrder.user_id != user_id
                )
                .order_by(LimitOrder.price.desc())
                .first()
            )

        if matching_order is None:
            break

        p = matching_order.price

        if remaining > 0:
            # market order is buyer (a_plus), limit order is seller (a_minus)
            a_plus = remaining
            a_minus = matching_order.amount  # negative
            A = min(-a_minus, a_plus)
            buyer_id = user_id
            seller_id = matching_order.user_id
        else:
            # market order is seller (a_minus), limit order is buyer (a_plus)
            a_minus = remaining
            a_plus = matching_order.amount  # positive
            A = min(-a_minus, a_plus)
            seller_id = user_id
            buyer_id = matching_order.user_id

        # Update balances
        seller = db.query(User).filter(User.id == seller_id).first()
        buyer = db.query(User).filter(User.id == buyer_id).first()
        seller.balance += A * p
        buyer.balance -= A * p

        # Update share positions
        seller_pos = _get_or_create_position(db, seller_id, statement_id)
        buyer_pos = _get_or_create_position(db, buyer_id, statement_id)
        seller_pos.shares -= A
        buyer_pos.shares += A

        # Record trade
        trade = Trade(
            id=str(uuid.uuid4()),
            statement_id=statement_id,
            buyer_id=buyer_id,
            seller_id=seller_id,
            amount=A,
            price=p,
            executed_at=datetime.utcnow()
        )
        db.add(trade)
        trades.append(trade)

        # Update the market order and its counterparty order using the
        # market order's original side. Checking the updated remainder here
        # would misclassify an exact fill (remaining == 0).
        if remaining > 0:
            # Market order was the buyer; limit order was the seller.
            remaining -= A
            matching_order.amount += A
        else:
            # Market order was the seller; limit order was the buyer.
            remaining += A
            matching_order.amount -= A

        if abs(matching_order.amount) < 1e-9:
            db.delete(matching_order)

        db.flush()

    db.commit()
    return trades
