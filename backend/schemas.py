from pydantic import BaseModel, field_validator
from typing import Optional
from datetime import datetime

class UserCreate(BaseModel):
    username: str

class UserResponse(BaseModel):
    id: str
    username: str
    balance: float
    model_config = {"from_attributes": True}

class PositionResponse(BaseModel):
    statement_id: str
    shares: float
    model_config = {"from_attributes": True}

class UserDetailResponse(UserResponse):
    positions: list[PositionResponse] = []

class StatementCreate(BaseModel):
    creator_id: str
    description: str

class StatementResponse(BaseModel):
    id: str
    creator_id: str
    description: str
    resolved: bool
    outcome: Optional[bool]
    model_config = {"from_attributes": True}

class StatementResolve(BaseModel):
    creator_id: str
    outcome: bool

class LimitOrderCreate(BaseModel):
    user_id: str
    amount: float
    price: float

    @field_validator("price")
    @classmethod
    def price_must_be_valid(cls, v):
        if not (0.0 <= v <= 1.0):
            raise ValueError("price must be between 0 and 1")
        return v

    @field_validator("amount")
    @classmethod
    def amount_nonzero(cls, v):
        if v == 0:
            raise ValueError("amount must be non-zero")
        return v

class LimitOrderResponse(BaseModel):
    id: str
    statement_id: str
    user_id: str
    amount: float
    price: float
    created_at: datetime
    model_config = {"from_attributes": True}

class MarketOrderCreate(BaseModel):
    user_id: str
    amount: float

    @field_validator("amount")
    @classmethod
    def amount_nonzero(cls, v):
        if v == 0:
            raise ValueError("amount must be non-zero")
        return v

class TradeResponse(BaseModel):
    id: str
    statement_id: str
    buyer_id: str
    seller_id: str
    amount: float
    price: float
    executed_at: datetime
    model_config = {"from_attributes": True}

class OrderBookResponse(BaseModel):
    buy_orders: list[LimitOrderResponse]
    sell_orders: list[LimitOrderResponse]

class StatementDetailResponse(StatementResponse):
    order_book: OrderBookResponse
    trades: list[TradeResponse]

class IntegrityResponse(BaseModel):
    status: str
    balance_sum: float
    message: str
