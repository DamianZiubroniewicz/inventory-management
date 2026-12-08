"""
Regression tests for data integrity, input validation, filters and id generation.
"""
import math
import sys
from pathlib import Path

import pytest

import main as main_module

# mock_data lives next to main.py; conftest already put server/ on sys.path
import mock_data


class TestDataIntegrity:
    """Ids and order numbers must be unique so lookups return the right record."""

    def test_ids_unique_across_datasets(self):
        for name, rows, key in (
            ("orders", mock_data.orders, "id"),
            ("orders", mock_data.orders, "order_number"),
            ("inventory", mock_data.inventory_items, "id"),
            ("backlog", mock_data.backlog_items, "id"),
        ):
            values = [r[key] for r in rows]
            assert len(values) == len(set(values)), f"duplicate {name}.{key}"

    def test_validate_unique_ids_raises_on_duplicates(self, monkeypatch):
        monkeypatch.setattr(mock_data, "orders", mock_data.orders + [mock_data.orders[0]])
        with pytest.raises(ValueError):
            mock_data.validate_unique_ids()

    def test_get_order_returns_matching_order(self, client):
        for order in client.get("/api/orders").json():
            fetched = client.get(f"/api/orders/{order['id']}").json()
            assert fetched["order_number"] == order["order_number"]

    def test_delivered_orders_have_actual_delivery(self, client):
        for order in client.get("/api/orders", params={"status": "Delivered"}).json():
            assert order["actual_delivery"] and order["actual_delivery"] >= order["order_date"]


class TestRestockingInputs:
    def test_infinite_or_nan_budget_rejected(self, client):
        for bad in ("inf", "-inf", "nan", "Infinity"):
            assert client.get("/api/restocking/recommendations", params={"budget": bad}).status_code == 422

    def test_infinite_budget_in_order_body_rejected(self, client):
        # json.dumps would emit Infinity; send it raw as a client could
        resp = client.post(
            "/api/restocking/orders",
            content='{"budget": Infinity, "items": [{"sku": "X", "quantity": 1}]}',
            headers={"content-type": "application/json"},
        )
        assert resp.status_code == 422

    def test_restock_order_ids_unique(self, client):
        recs = client.get("/api/restocking/recommendations", params={"budget": 1e9}).json()
        first = recs["items"][0]
        second = recs["items"][1]
        ids = []
        for item in (first, second):
            body = {"budget": 1e9, "items": [{"sku": item["sku"], "quantity": 1}]}
            ids.append(client.post("/api/restocking/orders", json=body).json()["id"])
        assert len(set(ids)) == 2


class TestTaskValidationAndIds:
    def _post(self, client, **overrides):
        body = {"title": "Check stock", "priority": "high", "dueDate": "2025-12-01", **overrides}
        return client.post("/api/tasks", json=body)

    def test_ids_not_reused_after_delete(self, client):
        a = self._post(client).json()["id"]
        b = self._post(client).json()["id"]
        client.delete(f"/api/tasks/{a}")
        c = self._post(client).json()["id"]
        assert len({a, b, c}) == 3
        assert c > b

    def test_whitespace_title_rejected(self, client):
        assert self._post(client, title="   ").status_code == 422

    def test_title_is_stripped(self, client):
        assert self._post(client, title="  hi  ").json()["title"] == "hi"

    @pytest.mark.parametrize("bad", ["", "not a date", "2025-13-01", "2025-02-30", "12/01/2025", "20251201"])
    def test_invalid_due_date_rejected(self, client, bad):
        assert self._post(client, dueDate=bad).status_code == 422


class TestPurchaseOrderValidation:
    def _post(self, client, **overrides):
        item_id = client.get("/api/backlog").json()[0]["id"]
        body = {
            "backlog_item_id": item_id, "supplier_name": "Acme", "quantity": 10,
            "unit_cost": 5.0, "expected_delivery_date": "2025-12-20", **overrides,
        }
        return client.post("/api/purchase-orders", json=body)

    def test_valid_po_accepted(self, client):
        assert self._post(client).status_code == 201

    @pytest.mark.parametrize("overrides", [
        {"supplier_name": "   "},
        {"expected_delivery_date": "soon"},
        {"expected_delivery_date": "2025-02-30"},
        {"quantity": 0},
        {"quantity": 10_000_000},
        {"unit_cost": -1},
    ])
    def test_invalid_po_rejected(self, client, overrides):
        assert self._post(client, **overrides).status_code == 422

    def test_zero_unit_cost_allowed(self, client):
        assert self._post(client, unit_cost=0).status_code == 201

    def test_po_ids_monotonic_across_items(self, client):
        ids = []
        for item in client.get("/api/backlog").json()[:2]:
            body = {"backlog_item_id": item["id"], "supplier_name": "A", "quantity": 1,
                    "unit_cost": 1, "expected_delivery_date": "2025-12-20"}
            ids.append(client.post("/api/purchase-orders", json=body).json()["id"])
        assert len(set(ids)) == 2


class TestMonthFilterValidation:
    ENDPOINTS = ["/api/orders", "/api/dashboard/summary", "/api/reports/quarterly", "/api/reports/monthly-trends"]

    @pytest.mark.parametrize("bad", ["Q5-2025", "Q0-2025", "2025-13", "2025-00", "2025-1", "2025-0", "abc", "2025"])
    def test_invalid_month_rejected(self, client, bad):
        for url in self.ENDPOINTS:
            assert client.get(url, params={"month": bad}).status_code == 422, (url, bad)

    def test_all_and_omitted_accepted(self, client):
        for url in self.ENDPOINTS:
            assert client.get(url, params={"month": "all"}).status_code == 200
            assert client.get(url).status_code == 200

    def test_month_is_exact_match(self, client):
        orders = client.get("/api/orders", params={"month": "2025-10"}).json()
        assert orders and all(o["order_date"][:7] == "2025-10" for o in orders)

    def test_unknown_year_quarter_returns_empty(self, client):
        assert client.get("/api/orders", params={"month": "Q1-2026"}).json() == []

    def test_quarter_matches_its_months(self, client):
        q4 = client.get("/api/orders", params={"month": "Q4-2025"}).json()
        months = [o for m in ("2025-10", "2025-11", "2025-12")
                  for o in client.get("/api/orders", params={"month": m}).json()]
        assert len(q4) == len(months) > 0

    def test_quarterly_report_total_matches_orders(self, client):
        q = client.get("/api/reports/quarterly").json()
        assert sum(x["total_orders"] for x in q) == len(client.get("/api/orders").json())


class TestWarehouseFilterCase:
    @pytest.mark.parametrize("url", ["/api/orders", "/api/inventory"])
    def test_warehouse_case_insensitive(self, client, url):
        exact = client.get(url, params={"warehouse": "London"}).json()
        assert exact
        assert client.get(url, params={"warehouse": "london"}).json() == exact
        assert client.get(url, params={"warehouse": "LONDON"}).json() == exact


class TestDashboardRounding:
    def test_total_orders_value_rounded(self, client):
        value = client.get("/api/dashboard/summary").json()["total_orders_value"]
        assert value == round(value, 2)


class TestSpendingConsistency:
    def test_summary_matches_monthly_sums(self, client):
        summary = client.get("/api/spending/summary").json()
        monthly = client.get("/api/spending/monthly").json()
        for key, field in (("total_procurement_cost", "procurement"), ("total_operational_cost", "operational"),
                           ("total_labor_cost", "labor"), ("total_overhead", "overhead")):
            assert summary[key] == pytest.approx(sum(m[field] for m in monthly))

    def test_category_spending_consistent(self, client):
        cats = client.get("/api/spending/categories").json()
        summary = client.get("/api/spending/summary").json()
        assert sum(c["percentage"] for c in cats) == pytest.approx(100)
        assert sum(c["amount"] for c in cats) == pytest.approx(summary["total_procurement_cost"], abs=0.05)

    def test_transactions_use_real_warehouses_and_categories(self, client):
        warehouses = {i["warehouse"] for i in client.get("/api/inventory").json()}
        cat_names = {c["category"] for c in client.get("/api/spending/categories").json()}
        cat_names |= {"Operational", "Overhead", "Labor"}
        for t in client.get("/api/spending/transactions").json():
            assert t["warehouse"] in warehouses
            assert t["category"] in cat_names
