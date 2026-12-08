"""
Tests for task, purchase order, and backlog-link endpoints, plus the quarterly report.
"""


class TestTaskEndpoints:
    """Test suite for /api/tasks."""

    def _create(self, client, title="Check stock"):
        return client.post("/api/tasks", json={"title": title, "priority": "high", "dueDate": "2025-12-01"})

    def test_tasks_start_empty(self, client):
        """Test that no tasks exist before any are created."""
        response = client.get("/api/tasks")
        assert response.status_code == 200
        assert response.json() == []

    def test_create_task(self, client):
        """Test creating a task returns 201 with the frontend's task shape."""
        response = self._create(client)
        assert response.status_code == 201
        task = response.json()
        assert task["title"] == "Check stock"
        assert task["priority"] == "high"
        assert task["dueDate"] == "2025-12-01"
        assert task["status"] == "pending"
        # Must not collide with the small ids of the frontend's built-in mock tasks
        assert task["id"] >= 1000

    def test_invalid_task_rejected(self, client):
        """Test that blank titles and unknown priorities are rejected."""
        assert client.post("/api/tasks", json={"title": "", "priority": "high", "dueDate": "2025-12-01"}).status_code == 422
        assert client.post("/api/tasks", json={"title": "x", "priority": "urgent", "dueDate": "2025-12-01"}).status_code == 422

    def test_toggle_task(self, client):
        """Test toggling flips between pending and completed."""
        task_id = self._create(client).json()["id"]
        assert client.patch(f"/api/tasks/{task_id}").json()["status"] == "completed"
        assert client.patch(f"/api/tasks/{task_id}").json()["status"] == "pending"

    def test_delete_task(self, client):
        """Test deleting removes the task."""
        task_id = self._create(client).json()["id"]
        assert client.delete(f"/api/tasks/{task_id}").status_code == 200
        assert client.get("/api/tasks").json() == []

    def test_unknown_task_returns_404(self, client):
        """Test that toggling or deleting an unknown task returns 404."""
        assert client.patch("/api/tasks/99999").status_code == 404
        assert client.delete("/api/tasks/99999").status_code == 404


class TestPurchaseOrderEndpoints:
    """Test suite for /api/purchase-orders and its link to backlog items."""

    def _payload(self, backlog_item_id):
        return {
            "backlog_item_id": backlog_item_id,
            "supplier_name": "Acme Supply",
            "quantity": 100,
            "unit_cost": 12.5,
            "expected_delivery_date": "2025-12-20",
            "notes": "rush",
        }

    def _backlog_id(self, client):
        return client.get("/api/backlog").json()[0]["id"]

    def test_create_and_fetch_purchase_order(self, client):
        """Test creating a PO and fetching it by backlog item."""
        item_id = self._backlog_id(client)
        created = client.post("/api/purchase-orders", json=self._payload(item_id))
        assert created.status_code == 201
        po = created.json()
        assert po["backlog_item_id"] == item_id
        assert po["status"] == "Pending"
        assert "created_date" in po

        fetched = client.get(f"/api/purchase-orders/{item_id}")
        assert fetched.status_code == 200
        assert fetched.json()["id"] == po["id"]

    def test_backlog_exposes_purchase_order_id(self, client):
        """Test the backlog list links to the PO so the dashboard can show 'View PO'."""
        item_id = self._backlog_id(client)
        before = next(b for b in client.get("/api/backlog").json() if b["id"] == item_id)
        assert before["purchase_order_id"] is None
        assert before["has_purchase_order"] is False

        po = client.post("/api/purchase-orders", json=self._payload(item_id)).json()
        after = next(b for b in client.get("/api/backlog").json() if b["id"] == item_id)
        assert after["purchase_order_id"] == po["id"]
        assert after["has_purchase_order"] is True

    def test_duplicate_purchase_order_rejected(self, client):
        """Test that a backlog item can only have one PO."""
        item_id = self._backlog_id(client)
        assert client.post("/api/purchase-orders", json=self._payload(item_id)).status_code == 201
        assert client.post("/api/purchase-orders", json=self._payload(item_id)).status_code == 409

    def test_unknown_backlog_item_rejected(self, client):
        """Test creating a PO for a missing backlog item returns 404."""
        assert client.post("/api/purchase-orders", json=self._payload("does-not-exist")).status_code == 404

    def test_invalid_quantity_rejected(self, client):
        """Test that a non-positive quantity is rejected."""
        payload = {**self._payload(self._backlog_id(client)), "quantity": 0}
        assert client.post("/api/purchase-orders", json=payload).status_code == 422

    def test_missing_purchase_order_returns_404(self, client):
        """Test fetching a PO that does not exist returns 404."""
        assert client.get("/api/purchase-orders/nothing").status_code == 404


class TestQuarterlyReport:
    """Test suite for /api/reports/quarterly."""

    def test_quarters_cover_all_orders(self, client):
        """Test every 2025 order lands in exactly one quarter."""
        quarters = client.get("/api/reports/quarterly").json()
        orders = client.get("/api/orders").json()
        assert sum(q["total_orders"] for q in quarters) == len(
            [o for o in orders if o["order_date"].startswith("2025")]
        )
        assert [q["quarter"] for q in quarters] == sorted(q["quarter"] for q in quarters)


class TestReportFilters:
    """Test suite for the filter parameters on the /api/reports/* endpoints."""

    def test_status_filter_matches_orders_endpoint(self, client):
        """Test the monthly trend totals equal the filtered /api/orders count."""
        orders = client.get("/api/orders", params={"status": "Delivered"}).json()
        trends = client.get("/api/reports/monthly-trends", params={"status": "Delivered"}).json()
        assert sum(m["order_count"] for m in trends) == len(orders)

    def test_month_filter_limits_quarters(self, client):
        """Test a quarter filter leaves only that quarter in the quarterly report."""
        quarters = client.get("/api/reports/quarterly", params={"month": "Q1-2025"}).json()
        assert [q["quarter"] for q in quarters] == ["Q1-2025"]

    def test_warehouse_filter_reduces_revenue(self, client):
        """Test filtering by warehouse never increases total revenue."""
        all_rev = sum(m["revenue"] for m in client.get("/api/reports/monthly-trends").json())
        wh = client.get("/api/orders").json()[0]["warehouse"]
        wh_rev = sum(m["revenue"] for m in
                     client.get("/api/reports/monthly-trends", params={"warehouse": wh}).json())
        assert 0 < wh_rev <= all_rev

    def test_no_match_returns_empty_list(self, client):
        """Test filters matching nothing return an empty list, not an error."""
        resp = client.get("/api/reports/quarterly", params={"warehouse": "Nowhere"})
        assert resp.status_code == 200 and resp.json() == []
