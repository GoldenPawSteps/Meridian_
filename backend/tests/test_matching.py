import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database import Base, get_db
from api import app

# Use in-memory SQLite for tests; StaticPool ensures all sessions share one connection
TEST_DATABASE_URL = "sqlite://"

@pytest.fixture
def client():
    engine = create_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)


def create_user(client, username):
    r = client.post("/users", json={"username": username})
    assert r.status_code == 200
    return r.json()


def create_statement(client, creator_id, description):
    r = client.post("/statements", json={"creator_id": creator_id, "description": description})
    assert r.status_code == 200
    return r.json()


def place_limit_order(client, statement_id, user_id, amount, price):
    r = client.post(f"/statements/{statement_id}/limit_order",
                    json={"user_id": user_id, "amount": amount, "price": price})
    assert r.status_code == 200
    return r.json()


def place_market_order(client, statement_id, user_id, amount):
    r = client.post(f"/statements/{statement_id}/market_order",
                    json={"user_id": user_id, "amount": amount})
    assert r.status_code == 200
    return r.json()


def test_matching_correctness(client):
    seller = create_user(client, "seller")
    buyer = create_user(client, "buyer")
    creator = create_user(client, "creator")
    stmt = create_statement(client, creator["id"], "Will it rain?")

    # Seller places limit order to sell 10 shares at price 0.4
    place_limit_order(client, stmt["id"], seller["id"], -10, 0.4)

    # Buyer places market order to buy 5 shares
    trades = place_market_order(client, stmt["id"], buyer["id"], 5)

    assert len(trades) == 1
    trade = trades[0]
    assert trade["amount"] == 5.0
    assert trade["price"] == 0.4
    assert trade["buyer_id"] == buyer["id"]
    assert trade["seller_id"] == seller["id"]

    # Check balances: buyer paid 5 * 0.4 = 2.0, seller received 2.0
    buyer_r = client.get(f"/users/{buyer['id']}").json()
    seller_r = client.get(f"/users/{seller['id']}").json()
    assert abs(buyer_r["balance"] - (-2.0)) < 1e-9
    assert abs(seller_r["balance"] - 2.0) < 1e-9

    # Check positions
    buyer_pos = next(p for p in buyer_r["positions"] if p["statement_id"] == stmt["id"])
    seller_pos = next(p for p in seller_r["positions"] if p["statement_id"] == stmt["id"])
    assert abs(buyer_pos["shares"] - 5.0) < 1e-9
    assert abs(seller_pos["shares"] - (-5.0)) < 1e-9


def test_balance_conservation(client):
    users = [create_user(client, f"user_{i}") for i in range(4)]
    creator = create_user(client, "creator2")
    stmt = create_statement(client, creator["id"], "Balance test")

    # Multiple limit orders from different sellers
    place_limit_order(client, stmt["id"], users[0]["id"], -5, 0.3)
    place_limit_order(client, stmt["id"], users[1]["id"], -5, 0.5)

    # Buyers place market orders
    place_market_order(client, stmt["id"], users[2]["id"], 4)
    place_market_order(client, stmt["id"], users[3]["id"], 3)

    # Check integrity
    r = client.get("/integrity")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "pass"
    assert abs(data["balance_sum"]) < 1e-9


def test_resolution_payout(client):
    seller = create_user(client, "res_seller")
    buyer = create_user(client, "res_buyer")
    creator = create_user(client, "res_creator")
    stmt = create_statement(client, creator["id"], "Resolution test")

    # Seller sells 10 shares at 0.6, buyer buys 10 via market order
    place_limit_order(client, stmt["id"], seller["id"], -10, 0.6)
    place_market_order(client, stmt["id"], buyer["id"], 10)

    # Pre-resolution state
    buyer_before = client.get(f"/users/{buyer['id']}").json()
    assert abs(buyer_before["balance"] - (-6.0)) < 1e-9  # paid 10 * 0.6

    # Resolve True
    r = client.post(f"/statements/{stmt['id']}/resolve",
                    json={"creator_id": creator["id"], "outcome": True})
    assert r.status_code == 200

    # Buyer had +10 shares; should get +10 to balance
    buyer_after = client.get(f"/users/{buyer['id']}").json()
    assert abs(buyer_after["balance"] - (-6.0 + 10.0)) < 1e-9  # net +4.0

    # Seller had -10 shares; with outcome=True, balance += -10 * 1.0 = -10
    # Seller received 6.0 from selling, then owes 10.0 on resolution → net -4.0
    seller_after = client.get(f"/users/{seller['id']}").json()
    assert abs(seller_after["balance"] - (-4.0)) < 1e-9

    # Positions should be cleared
    assert buyer_after["positions"] == []
    assert seller_after["positions"] == []


def test_system_integrity(client):
    u1 = create_user(client, "int_u1")
    u2 = create_user(client, "int_u2")
    creator = create_user(client, "int_creator")
    stmt = create_statement(client, creator["id"], "Integrity statement")

    place_limit_order(client, stmt["id"], u1["id"], -8, 0.5)
    place_market_order(client, stmt["id"], u2["id"], 8)

    r = client.get("/integrity")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "pass"


def test_partial_fill(client):
    seller = create_user(client, "pf_seller")
    buyer = create_user(client, "pf_buyer")
    creator = create_user(client, "pf_creator")
    stmt = create_statement(client, creator["id"], "Partial fill test")

    # Seller wants to sell only 3 shares
    place_limit_order(client, stmt["id"], seller["id"], -3, 0.5)

    # Buyer wants to buy 10 shares via market order
    trades = place_market_order(client, stmt["id"], buyer["id"], 10)

    # Only 3 shares can be filled
    assert len(trades) == 1
    assert abs(trades[0]["amount"] - 3.0) < 1e-9

    # Buyer now holds 3 shares
    buyer_r = client.get(f"/users/{buyer['id']}").json()
    buyer_pos = next((p for p in buyer_r["positions"] if p["statement_id"] == stmt["id"]), None)
    assert buyer_pos is not None
    assert abs(buyer_pos["shares"] - 3.0) < 1e-9

    # Limit order should be gone (fully consumed)
    stmt_detail = client.get(f"/statements/{stmt['id']}").json()
    assert len(stmt_detail["order_book"]["sell_orders"]) == 0


def test_no_matching_orders(client):
    buyer = create_user(client, "nm_buyer")
    creator = create_user(client, "nm_creator")
    stmt = create_statement(client, creator["id"], "No match test")

    # Market order to buy with no sell limit orders
    trades = place_market_order(client, stmt["id"], buyer["id"], 5)

    # No trades should occur
    assert len(trades) == 0

    # Buyer balance unchanged
    buyer_r = client.get(f"/users/{buyer['id']}").json()
    assert abs(buyer_r["balance"] - 0.0) < 1e-9
