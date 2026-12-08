"""
Mock data for the Factory Inventory Management System
This module loads sample data from JSON files for inventory items, orders, demand forecasts, and backlog items.
All data is from September 2025 and includes warehouse, category, and date fields for filtering.
"""

import json
import os

# Get the directory where this file is located
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, 'data')

def load_json_file(filename):
    """Load data from a JSON file in the data directory"""
    filepath = os.path.join(DATA_DIR, filename)
    with open(filepath, 'r') as f:
        return json.load(f)

# Load all datasets from JSON files
inventory_items = load_json_file('inventory.json')
orders = load_json_file('orders.json')
demand_forecasts = load_json_file('demand_forecasts.json')
backlog_items = load_json_file('backlog_items.json')

# Load spending data
spending_data = load_json_file('spending.json')
spending_summary = spending_data['spending_summary']
monthly_spending = spending_data['monthly_spending']
category_spending = spending_data['category_spending']

# The summary totals are derived from monthly_spending so the two can never disagree
# (the JSON only stores the period-over-period change figures).
for _key, _field in (('total_procurement_cost', 'procurement'), ('total_operational_cost', 'operational'),
                     ('total_labor_cost', 'labor'), ('total_overhead', 'overhead')):
    spending_summary[_key] = sum(m[_field] for m in monthly_spending)

# Category amounts are each category's percentage share of total procurement spend
# (percentages in the JSON sum to 100), so the amounts add up to total_procurement_cost.
for _cat in category_spending:
    _cat['amount'] = round(spending_summary['total_procurement_cost'] * _cat['percentage'] / 100, 2)

# Load transactions
recent_transactions = load_json_file('transactions.json')

# Load purchase orders
purchase_orders = load_json_file('purchase_orders.json')

# All data is now loaded from JSON files in the data/ directory
# This allows for easier maintenance and updates of the sample data


def validate_unique_ids():
    """Fail fast at startup if ids / order numbers are duplicated (a duplicate makes
    GET /api/orders/{id} silently return the wrong record)."""
    checks = {
        'orders.id': [o['id'] for o in orders],
        'orders.order_number': [o['order_number'] for o in orders],
        'inventory.id': [i['id'] for i in inventory_items],
        'backlog.id': [b['id'] for b in backlog_items],
    }
    for name, values in checks.items():
        dupes = sorted({v for v in values if values.count(v) > 1})
        if dupes:
            raise ValueError(f"Duplicate {name} values in mock data: {dupes}")

validate_unique_ids()
