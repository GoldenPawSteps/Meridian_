import uuid
from datetime import datetime
from sqlalchemy import Column, String, Float, Boolean, DateTime, ForeignKey
from database import Base

def gen_uuid():
    return str(uuid.uuid4())

class User(Base):
    __tablename__ = "users"
    id = Column(String, primary_key=True, default=gen_uuid)
    username = Column(String, unique=True, nullable=False)
    balance = Column(Float, default=0.0)

class Statement(Base):
    __tablename__ = "statements"
    id = Column(String, primary_key=True, default=gen_uuid)
    creator_id = Column(String, ForeignKey("users.id"), nullable=False)
    description = Column(String, nullable=False)
    resolved = Column(Boolean, default=False)
    outcome = Column(Boolean, nullable=True)

class LimitOrder(Base):
    __tablename__ = "limit_orders"
    id = Column(String, primary_key=True, default=gen_uuid)
    statement_id = Column(String, ForeignKey("statements.id"), nullable=False)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    amount = Column(Float, nullable=False)  # positive = buy, negative = sell
    price = Column(Float, nullable=False)   # 0 to 1
    created_at = Column(DateTime, default=datetime.utcnow)

class Position(Base):
    __tablename__ = "positions"
    user_id = Column(String, ForeignKey("users.id"), primary_key=True)
    statement_id = Column(String, ForeignKey("statements.id"), primary_key=True)
    shares = Column(Float, default=0.0)

class Trade(Base):
    __tablename__ = "trades"
    id = Column(String, primary_key=True, default=gen_uuid)
    statement_id = Column(String, ForeignKey("statements.id"), nullable=False)
    buyer_id = Column(String, ForeignKey("users.id"), nullable=False)
    seller_id = Column(String, ForeignKey("users.id"), nullable=False)
    amount = Column(Float, nullable=False)
    price = Column(Float, nullable=False)
    executed_at = Column(DateTime, default=datetime.utcnow)
