"""
Tests for restocking API endpoints.
"""
from datetime import date, timedelta

import pytest

import main


@pytest.fixture(autouse=True)
def clear_restock_orders():
    """Restock orders live in a module-level list; reset it around every test."""
    main.restock_orders.clear()
    yield
    main.restock_orders.clear()


class TestRestockingEndpoints:
    """Test suite for restocking order endpoints."""

    def test_forecasts_include_pricing(self, client):
        """Test that every demand forecast has a unit cost and lead time."""
        response = client.get("/api/demand")
        assert response.status_code == 200

        for forecast in response.json():
            assert isinstance(forecast["unit_cost"], (int, float))
            assert forecast["unit_cost"] > 0
            assert isinstance(forecast["lead_time_days"], int)
            assert forecast["lead_time_days"] > 0

    def test_get_restock_orders_empty(self, client):
        """Test that the list starts empty."""
        response = client.get("/api/restocking/orders")
        assert response.status_code == 200
        assert response.json() == []

    def test_create_restock_order(self, client):
        """Test placing a valid restocking order."""
        payload = {
            "budget": 10000,
            "items": [
                {"item_sku": "WDG-001", "quantity": 100},  # 12.50 each, 14 days
                {"item_sku": "FLT-405", "quantity": 200},  # 8.20 each, 5 days
            ],
        }
        response = client.post("/api/restocking/orders", json=payload)
        assert response.status_code == 201

        order = response.json()
        assert order["order_number"] == "RST-0001"
        assert order["status"] == "Submitted"
        assert order["budget"] == 10000
        assert len(order["items"]) == 2
        assert order["items"][0]["item_name"] == "Industrial Widget Type A"
        assert order["items"][0]["line_total"] == 1250.0
        assert order["items"][1]["line_total"] == 1640.0
        assert order["total_cost"] == 2890.0

    def test_lead_time_is_slowest_item(self, client):
        """Test that order lead time and expected delivery follow the slowest item."""
        payload = {
            "budget": 50000,
            "items": [
                {"item_sku": "FLT-405", "quantity": 10},  # 5 days
                {"item_sku": "MTR-304", "quantity": 10},  # 21 days
            ],
        }
        order = client.post("/api/restocking/orders", json=payload).json()

        assert order["lead_time_days"] == 21
        assert order["submitted_date"] == date.today().isoformat()
        assert order["expected_delivery"] == (date.today() + timedelta(days=21)).isoformat()

    def test_get_restock_orders_newest_first(self, client):
        """Test that submitted orders are listed newest first."""
        for qty in (1, 2):
            client.post(
                "/api/restocking/orders",
                json={"budget": 1000, "items": [{"item_sku": "GSK-203", "quantity": qty}]},
            )

        data = client.get("/api/restocking/orders").json()
        assert [o["order_number"] for o in data] == ["RST-0002", "RST-0001"]

    def test_client_price_is_ignored(self, client):
        """Test that a unit cost sent by the client is not used."""
        payload = {
            "budget": 1000,
            "items": [{"item_sku": "WDG-001", "quantity": 10, "unit_cost": 0.01}],
        }
        order = client.post("/api/restocking/orders", json=payload).json()
        assert order["items"][0]["unit_cost"] == 12.5
        assert order["total_cost"] == 125.0

    def test_unknown_sku(self, client):
        """Test that an unknown SKU is rejected."""
        payload = {"budget": 1000, "items": [{"item_sku": "NOPE-999", "quantity": 1}]}
        response = client.post("/api/restocking/orders", json=payload)
        assert response.status_code == 400
        assert "unknown sku" in response.json()["detail"].lower()

    def test_over_budget(self, client):
        """Test that an order costing more than the budget is rejected and not saved."""
        payload = {"budget": 100, "items": [{"item_sku": "MTR-304", "quantity": 1}]}
        response = client.post("/api/restocking/orders", json=payload)
        assert response.status_code == 400
        assert "exceeds budget" in response.json()["detail"]
        assert client.get("/api/restocking/orders").json() == []

    def test_empty_items(self, client):
        """Test that an order with no items is rejected."""
        response = client.post("/api/restocking/orders", json={"budget": 1000, "items": []})
        assert response.status_code == 422

    def test_zero_quantity(self, client):
        """Test that a zero quantity is rejected."""
        payload = {"budget": 1000, "items": [{"item_sku": "WDG-001", "quantity": 0}]}
        response = client.post("/api/restocking/orders", json=payload)
        assert response.status_code == 422
