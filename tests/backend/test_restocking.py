"""
Tests for restocking API endpoints (recommendations and order submission).
"""
import pytest


class TestRestockRecommendationsEndpoint:
    """Test suite for the restock recommendations endpoint."""

    def test_get_recommendations_structure(self, client):
        """Test getting restock recommendations returns the expected shape."""
        response = client.get("/api/restocking/recommendations?budget=5000")
        assert response.status_code == 200

        data = response.json()
        assert "budget" in data
        assert "total_cost" in data
        assert "remaining_budget" in data
        assert "items" in data
        assert isinstance(data["items"], list)

        if len(data["items"]) > 0:
            item = data["items"][0]
            assert "item_sku" in item
            assert "item_name" in item
            assert "trend" in item
            assert "quantity_on_hand" in item
            assert "reorder_point" in item
            assert "unit_cost" in item
            assert "recommended_quantity" in item
            assert "estimated_cost" in item
            assert "priority" in item

    def test_recommendations_respect_budget(self, client):
        """Test that total recommended cost never exceeds the given budget."""
        response = client.get("/api/restocking/recommendations?budget=1000")
        data = response.json()

        assert data["total_cost"] <= 1000
        calculated_total = sum(item["estimated_cost"] for item in data["items"])
        assert abs(data["total_cost"] - calculated_total) < 0.01

    def test_zero_budget_returns_no_items(self, client):
        """Test that a zero budget returns an empty recommendation list."""
        response = client.get("/api/restocking/recommendations?budget=0")
        assert response.status_code == 200

        data = response.json()
        assert data["items"] == []
        assert data["total_cost"] == 0

    def test_high_priority_items_ranked_first(self, client):
        """Test that low-stock, increasing-trend items are recommended before lower-priority items."""
        response = client.get("/api/restocking/recommendations?budget=15000")
        data = response.json()

        priorities = [item["priority"] for item in data["items"]]
        tier_rank = {"high": 0, "medium": 1, "low": 2}
        ranks = [tier_rank[p] for p in priorities]

        # Ranks should never decrease (higher-priority items come first)
        assert ranks == sorted(ranks)

    def test_recommended_quantity_is_positive(self, client):
        """Test that every recommended item has a positive quantity and cost."""
        response = client.get("/api/restocking/recommendations?budget=15000")
        data = response.json()

        for item in data["items"]:
            assert item["recommended_quantity"] > 0
            assert item["estimated_cost"] > 0
            assert item["priority"] in ["high", "medium", "low"]


class TestRestockOrderSubmission:
    """Test suite for placing a restocking order."""

    def test_place_order_appears_in_purchase_orders(self, client):
        """Test that submitting a restock order adds entries to /api/purchase-orders."""
        before_response = client.get("/api/purchase-orders")
        before_count = len(before_response.json())

        payload = {
            "budget": 500,
            "items": [
                {
                    "item_sku": "TEST-SKU-1",
                    "item_name": "Test Widget",
                    "quantity": 10,
                    "unit_cost": 5.0
                }
            ]
        }
        response = client.post("/api/restocking/orders", json=payload)
        assert response.status_code == 200

        created = response.json()
        assert len(created) == 1
        assert created[0]["item_sku"] == "TEST-SKU-1"
        assert created[0]["quantity"] == 10
        assert created[0]["status"] == "Submitted"
        assert created[0]["lead_time_days"] == 7

        after_response = client.get("/api/purchase-orders")
        after_orders = after_response.json()
        assert len(after_orders) == before_count + 1
        assert any(po["item_sku"] == "TEST-SKU-1" for po in after_orders)

    def test_place_order_multiple_items(self, client):
        """Test submitting a restock order with multiple line items."""
        payload = {
            "budget": 1000,
            "items": [
                {"item_sku": "TEST-SKU-2", "item_name": "Test A", "quantity": 5, "unit_cost": 10.0},
                {"item_sku": "TEST-SKU-3", "item_name": "Test B", "quantity": 3, "unit_cost": 20.0}
            ]
        }
        response = client.post("/api/restocking/orders", json=payload)
        assert response.status_code == 200

        created = response.json()
        assert len(created) == 2
        skus = [po["item_sku"] for po in created]
        assert "TEST-SKU-2" in skus
        assert "TEST-SKU-3" in skus
