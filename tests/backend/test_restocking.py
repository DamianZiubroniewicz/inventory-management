"""
Tests for restocking API endpoints (recommendations and submitted orders).
"""
import pytest


@pytest.fixture
def full_recommendation(client):
    """Recommendation with a budget large enough to cover every shortfall."""
    needed = client.get("/api/restocking/recommendations?budget=0").json()["total_needed_cost"]
    return client.get(f"/api/restocking/recommendations?budget={needed}").json()


class TestRestockRecommendations:
    """Test suite for GET /api/restocking/recommendations."""

    def test_get_recommendations_structure(self, client):
        """Test the response shape and item fields."""
        response = client.get("/api/restocking/recommendations?budget=50000")
        assert response.status_code == 200

        data = response.json()
        for field in ("budget", "items", "total_cost", "remaining_budget", "total_needed_cost"):
            assert field in data
        assert len(data["items"]) > 0

        for item in data["items"]:
            for field in ("sku", "name", "category", "trend", "shortfall", "quantity",
                          "unit_cost", "line_total", "lead_time_days"):
                assert field in item

    def test_zero_budget_returns_no_items(self, client):
        """Test that a zero budget recommends nothing but still reports the needed cost."""
        data = client.get("/api/restocking/recommendations?budget=0").json()
        assert data["items"] == []
        assert data["total_cost"] == 0
        assert data["total_needed_cost"] > 0

    def test_budget_is_never_exceeded(self, client):
        """Test that planned spend stays within the budget for a range of budgets."""
        for budget in (1, 100, 1000, 10000, 25000, 60000):
            data = client.get(f"/api/restocking/recommendations?budget={budget}").json()
            assert data["total_cost"] <= budget
            assert abs(data["remaining_budget"] - (budget - data["total_cost"])) < 0.01

    def test_line_totals_add_up(self, client):
        """Test that line totals and the order total are consistent."""
        data = client.get("/api/restocking/recommendations?budget=30000").json()
        for item in data["items"]:
            assert abs(item["line_total"] - item["quantity"] * item["unit_cost"]) < 0.01
            assert 0 < item["quantity"] <= item["shortfall"]
        assert abs(data["total_cost"] - sum(i["line_total"] for i in data["items"])) < 0.01

    def test_full_budget_covers_every_shortfall(self, full_recommendation):
        """Test that a budget equal to total_needed_cost buys the full shortfall of every item."""
        assert len(full_recommendation["items"]) > 0
        for item in full_recommendation["items"]:
            assert item["quantity"] == item["shortfall"]
        assert abs(full_recommendation["total_cost"] - full_recommendation["total_needed_cost"]) < 0.01

    def test_items_without_shortfall_are_excluded(self, client, full_recommendation):
        """Test that decreasing/stable items with enough stock are not recommended."""
        skus = {i["sku"] for i in full_recommendation["items"]}
        forecasts = {f["item_sku"]: f for f in client.get("/api/demand").json()}
        for sku, forecast in forecasts.items():
            if forecast["forecasted_demand"] <= forecast["quantity_on_hand"]:
                assert sku not in skus

    def test_negative_budget_rejected(self, client):
        """Test that a negative budget is a validation error."""
        response = client.get("/api/restocking/recommendations?budget=-5")
        assert response.status_code == 422

    def test_higher_budget_never_spends_less(self, client):
        """Test that spend grows (or stays equal) as the budget grows."""
        spends = [
            client.get(f"/api/restocking/recommendations?budget={b}").json()["total_cost"]
            for b in (0, 500, 2000, 8000, 30000)
        ]
        assert spends == sorted(spends)


class TestRestockOrders:
    """Test suite for POST/GET /api/restocking/orders."""

    def _first_item(self, full_recommendation):
        item = full_recommendation["items"][0]
        return {"sku": item["sku"], "quantity": item["quantity"]}, item

    def test_create_order(self, client, full_recommendation):
        """Test submitting an order returns 201 with the expected fields."""
        line, item = self._first_item(full_recommendation)
        response = client.post("/api/restocking/orders", json={"budget": 50000, "items": [line]})
        assert response.status_code == 201

        data = response.json()
        assert data["status"] == "Submitted"
        assert data["order_number"].startswith("RST-")
        assert data["lead_time_days"] == item["lead_time_days"]
        assert abs(data["total_cost"] - item["line_total"]) < 0.01
        assert "expected_delivery" in data and "order_date" in data

    def test_totals_are_recomputed_server_side(self, client, full_recommendation):
        """Test that client-supplied prices are ignored."""
        line, item = self._first_item(full_recommendation)
        line = {**line, "unit_cost": 0.01, "line_total": 0.01}
        data = client.post("/api/restocking/orders", json={"budget": 50000, "items": [line]}).json()
        assert abs(data["total_cost"] - item["line_total"]) < 0.01

    def test_lead_time_is_slowest_line(self, client, full_recommendation):
        """Test that the order lead time is the maximum across its lines."""
        items = full_recommendation["items"]
        lines = [{"sku": i["sku"], "quantity": 1} for i in items]
        data = client.post("/api/restocking/orders", json={"budget": 50000, "items": lines}).json()
        assert data["lead_time_days"] == max(i["lead_time_days"] for i in items)

    def test_submitted_order_appears_in_list(self, client, full_recommendation):
        """Test that a submitted order is returned, newest first."""
        line, _ = self._first_item(full_recommendation)
        small = {"sku": line["sku"], "quantity": 1}
        first = client.post("/api/restocking/orders", json={"budget": 1000, "items": [small]}).json()
        second = client.post("/api/restocking/orders", json={"budget": 1000, "items": [small]}).json()

        response = client.get("/api/restocking/orders")
        assert response.status_code == 200
        ids = [o["id"] for o in response.json()]
        assert first["id"] in ids and second["id"] in ids
        assert ids.index(second["id"]) < ids.index(first["id"])

    def test_empty_items_rejected(self, client):
        """Test that an order with no items is a validation error."""
        response = client.post("/api/restocking/orders", json={"budget": 100, "items": []})
        assert response.status_code == 422

    def test_zero_quantity_rejected(self, client, full_recommendation):
        """Test that a zero-quantity line is a validation error."""
        line, _ = self._first_item(full_recommendation)
        response = client.post(
            "/api/restocking/orders",
            json={"budget": 100, "items": [{"sku": line["sku"], "quantity": 0}]},
        )
        assert response.status_code == 422

    def test_unknown_sku_rejected(self, client):
        """Test that an unknown SKU is rejected with a detail message."""
        response = client.post(
            "/api/restocking/orders",
            json={"budget": 100, "items": [{"sku": "NOPE-000", "quantity": 1}]},
        )
        assert response.status_code == 422
        assert "detail" in response.json()

    def test_order_reduces_remaining_shortfall(self, client, full_recommendation):
        """Test that ordering covers the shortfall so it cannot be ordered twice."""
        line, item = self._first_item(full_recommendation)
        assert client.post("/api/restocking/orders", json={"budget": 50000, "items": [line]}).status_code == 201

        needed = client.get("/api/restocking/recommendations?budget=0").json()["total_needed_cost"]
        again = client.get(f"/api/restocking/recommendations?budget={needed}").json()
        assert item["sku"] not in {i["sku"] for i in again["items"]}

        # Re-submitting the same quantity is rejected
        repeat = client.post("/api/restocking/orders", json={"budget": 50000, "items": [line]})
        assert repeat.status_code == 422

    def test_quantity_above_shortfall_rejected(self, client, full_recommendation):
        """Test that ordering more than the remaining shortfall is rejected."""
        line, item = self._first_item(full_recommendation)
        too_many = {"sku": line["sku"], "quantity": item["shortfall"] + 1}
        response = client.post("/api/restocking/orders", json={"budget": 10**9, "items": [too_many]})
        assert response.status_code == 422

    def test_total_above_budget_rejected(self, client, full_recommendation):
        """Test that an order costing more than its stated budget is rejected."""
        line, _ = self._first_item(full_recommendation)
        response = client.post("/api/restocking/orders", json={"budget": 1, "items": [line]})
        assert response.status_code == 422
