from fastapi import FastAPI, HTTPException, Query
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import re
import threading
from datetime import date, datetime, timedelta
from typing import List, Optional
from pydantic import BaseModel, Field, field_validator
from mock_data import inventory_items, orders, demand_forecasts, backlog_items, spending_summary, monthly_spending, category_spending, recent_transactions, purchase_orders

app = FastAPI(title="Factory Inventory Management System")

# Accepted `month` values: 'all', a month (2025-09) or a quarter (Q3-2025).
# Anything else is rejected with 422 instead of silently returning all data.
MONTH_PATTERN = r'^(all|\d{4}-(0[1-9]|1[0-2])|Q[1-4]-\d{4})$'
MONTH_QUERY = Query(None, pattern=MONTH_PATTERN)

def quarter_of(order_date: str) -> Optional[str]:
    """Quarter label (e.g. 'Q3-2025') derived from an ISO date string, or None if unparseable."""
    match = re.match(r'^(\d{4})-(0[1-9]|1[0-2])', order_date or '')
    if not match:
        return None
    return f"Q{(int(match.group(2)) - 1) // 3 + 1}-{match.group(1)}"

def filter_by_month(items: list, month: Optional[str]) -> list:
    """Filter items by month (YYYY-MM) or quarter (Qn-YYYY) based on order_date field"""
    if not month or month == 'all':
        return items

    if month.startswith('Q'):
        return [item for item in items if quarter_of(item.get('order_date', '')) == month]
    # Exact month match on the YYYY-MM prefix (a substring match would let '2025-1' hit Oct-Dec)
    return [item for item in items if item.get('order_date', '')[:7] == month]

def apply_filters(items: list, warehouse: Optional[str] = None, category: Optional[str] = None,
                 status: Optional[str] = None) -> list:
    """Apply common filters to a list of items"""
    filtered = items

    if warehouse and warehouse != 'all':
        # Case-insensitive, consistent with category and status
        filtered = [item for item in filtered if (item.get('warehouse') or '').lower() == warehouse.lower()]

    if category and category != 'all':
        filtered = [item for item in filtered if item.get('category', '').lower() == category.lower()]

    if status and status != 'all':
        filtered = [item for item in filtered if item.get('status', '').lower() == status.lower()]

    return filtered

@app.exception_handler(RequestValidationError)
async def validation_error_handler(request, exc: RequestValidationError):
    """Return 422 without echoing the rejected input: a body value of Infinity/NaN would
    otherwise make the default handler fail to serialise its own error (500)."""
    errors = [{'loc': e['loc'], 'msg': e['msg'], 'type': e['type']} for e in exc.errors()]
    return JSONResponse(status_code=422, content={'detail': errors})

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Data models
class InventoryItem(BaseModel):
    id: str
    sku: str
    name: str
    category: str
    warehouse: str
    quantity_on_hand: int
    reorder_point: int
    unit_cost: float
    location: str
    last_updated: str

class Order(BaseModel):
    id: str
    order_number: str
    customer: str
    items: List[dict]
    status: str
    order_date: str
    expected_delivery: str
    total_value: float
    actual_delivery: Optional[str] = None
    warehouse: Optional[str] = None
    category: Optional[str] = None

class DemandForecast(BaseModel):
    id: str
    item_sku: str
    item_name: str
    current_demand: int
    forecasted_demand: int
    trend: str
    period: str
    # Added for restocking; Optional so forecasts without cost data still validate
    category: Optional[str] = None
    unit_cost: Optional[float] = None
    quantity_on_hand: Optional[int] = None

class BacklogItem(BaseModel):
    id: str
    order_id: str
    item_sku: str
    item_name: str
    quantity_needed: int
    quantity_available: int
    days_delayed: int
    priority: str
    has_purchase_order: Optional[bool] = False
    purchase_order_id: Optional[str] = None

class PurchaseOrder(BaseModel):
    id: str
    backlog_item_id: str
    supplier_name: str
    quantity: int
    unit_cost: float
    expected_delivery_date: str
    status: str
    created_date: str
    notes: Optional[str] = None

# Sanity bounds for purchase order inputs
MAX_PO_QUANTITY = 1_000_000
MAX_PO_UNIT_COST = 1_000_000

class CreatePurchaseOrderRequest(BaseModel):
    backlog_item_id: str
    supplier_name: str
    quantity: int = Field(gt=0, le=MAX_PO_QUANTITY)
    unit_cost: float = Field(ge=0, le=MAX_PO_UNIT_COST, allow_inf_nan=False)
    expected_delivery_date: str
    notes: Optional[str] = None

    @field_validator('supplier_name')
    @classmethod
    def supplier_not_blank(cls, v):
        v = v.strip()
        if not v:
            raise ValueError('supplier_name must not be blank')
        return v

    @field_validator('expected_delivery_date')
    @classmethod
    def delivery_date_valid(cls, v):
        # Accept a plain date or a full ISO datetime; both must be real calendar values
        try:
            datetime.fromisoformat(v)
        except ValueError:
            raise ValueError('expected_delivery_date must be a valid ISO date')
        return v

# Ids for tasks created through the API start high so they never collide with the
# frontend's mock task ids, which the UI checks first.
NEXT_TASK_ID_START = 1000

# Guards check-then-append sequences and id counters; sync endpoints run in a thread pool.
create_lock = threading.Lock()
# Monotonic id counters. Deriving ids from len(list)+1 reuses ids after deletes and duplicates them.
id_counters = {'restock': 1, 'purchase_order': 1, 'task': NEXT_TASK_ID_START}

def next_id(name: str) -> int:
    """Return the next id for a counter. Callers must hold create_lock."""
    value = id_counters[name]
    id_counters[name] += 1
    return value

def reset_id_counters() -> None:
    """Restart all counters (used by tests; the server only ever counts up)."""
    id_counters.update({'restock': 1, 'purchase_order': 1, 'task': NEXT_TASK_ID_START})

# Restocking
# Stand-in for real supplier data (none exists in the demo dataset): typical days
# from placing a restock order to delivery, by item category.
LEAD_TIME_DAYS_BY_CATEGORY = {
    'Circuit Boards': 10,
    'Sensors': 14,
    'Actuators': 21,
    'Controllers': 18,
    'Power Supplies': 7,
}
DEFAULT_LEAD_TIME_DAYS = 14

# Growing demand is more urgent to cover than flat demand; shrinking demand least.
TREND_WEIGHT = {'increasing': 1.5, 'stable': 1.0, 'decreasing': 0.5}

# Submitted restocking orders; in-memory only, so they reset when the server restarts
submitted_orders: list = []

class RestockItem(BaseModel):
    sku: str
    name: str
    category: str
    trend: str
    shortfall: int
    quantity: int
    unit_cost: float
    line_total: float
    lead_time_days: int

class RestockRecommendation(BaseModel):
    budget: float
    items: List[RestockItem]
    total_cost: float
    remaining_budget: float
    total_needed_cost: float  # cost to cover every shortfall; used as the slider maximum

class RestockOrderLine(BaseModel):
    sku: str
    quantity: int = Field(gt=0)

class CreateRestockOrderRequest(BaseModel):
    budget: float = Field(ge=0, allow_inf_nan=False)
    items: List[RestockOrderLine] = Field(min_length=1)

class SubmittedOrder(BaseModel):
    id: str
    order_number: str
    items: List[RestockItem]
    total_cost: float
    budget: float
    order_date: str
    lead_time_days: int
    expected_delivery: str
    status: str

def lead_time_for(category: Optional[str]) -> int:
    return LEAD_TIME_DAYS_BY_CATEGORY.get(category, DEFAULT_LEAD_TIME_DAYS)

def quantity_on_order(sku: str) -> int:
    """Units of a SKU already covered by submitted restocking orders."""
    return sum(i['quantity'] for o in submitted_orders for i in o['items'] if i['sku'] == sku)

def remaining_shortfall(forecast: dict) -> int:
    """Forecasted demand not yet covered by stock on hand or by submitted orders."""
    # Submitted orders count as incoming stock; without this the same shortfall could be
    # ordered again and again because on-hand quantities in the demo data never change.
    covered = (forecast.get('quantity_on_hand') or 0) + quantity_on_order(forecast['item_sku'])
    return max(forecast['forecasted_demand'] - covered, 0)

def restock_candidates() -> list:
    """Forecasts that still need restocking after stock on hand and open orders.

    Forecasts without cost/stock data are skipped because they cannot be priced.
    """
    candidates = []
    for f in demand_forecasts:
        if f.get('unit_cost') is None or f.get('quantity_on_hand') is None:
            continue
        shortfall = remaining_shortfall(f)
        if shortfall > 0:
            candidates.append({**f, 'shortfall': shortfall})
    return candidates

def to_restock_item(forecast: dict, shortfall: int, quantity: int) -> dict:
    category = forecast.get('category') or ''
    return {
        'sku': forecast['item_sku'],
        'name': forecast['item_name'],
        'category': category,
        'trend': forecast['trend'],
        'shortfall': shortfall,
        'quantity': quantity,
        'unit_cost': forecast['unit_cost'],
        'line_total': round(quantity * forecast['unit_cost'], 2),
        'lead_time_days': lead_time_for(category),
    }

# Tasks created through the API (the frontend keeps its own mock tasks with small ids)
tasks: list = []

def parse_iso_date(value: str) -> str:
    """Validate a strict YYYY-MM-DD calendar date (what <input type="date"> sends)."""
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', value):
        raise ValueError('must be a date in YYYY-MM-DD format')
    try:
        date.fromisoformat(value)
    except ValueError:
        raise ValueError('must be a valid calendar date')
    return value

class Task(BaseModel):
    id: int
    title: str
    priority: str
    dueDate: str  # camelCase to match the frontend's task shape
    status: str = 'pending'

class CreateTaskRequest(BaseModel):
    title: str
    priority: str = Field('medium', pattern='^(high|medium|low)$')
    dueDate: str

    @field_validator('title')
    @classmethod
    def title_not_blank(cls, v):
        # Strip first so whitespace-only titles are rejected rather than stored empty
        v = v.strip()
        if not v:
            raise ValueError('title must not be blank')
        return v

    @field_validator('dueDate')
    @classmethod
    def due_date_valid(cls, v):
        return parse_iso_date(v)

# API endpoints
@app.get("/")
def root():
    return {"message": "Factory Inventory Management System API", "version": "1.0.0"}

@app.get("/api/inventory", response_model=List[InventoryItem])
def get_inventory(
    warehouse: Optional[str] = None,
    category: Optional[str] = None
):
    """Get all inventory items with optional filtering"""
    return apply_filters(inventory_items, warehouse, category)

@app.get("/api/inventory/{item_id}", response_model=InventoryItem)
def get_inventory_item(item_id: str):
    """Get a specific inventory item"""
    item = next((item for item in inventory_items if item["id"] == item_id), None)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return item

@app.get("/api/orders", response_model=List[Order])
def get_orders(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = MONTH_QUERY
):
    """Get all orders with optional filtering"""
    filtered_orders = apply_filters(orders, warehouse, category, status)
    filtered_orders = filter_by_month(filtered_orders, month)
    return filtered_orders

@app.get("/api/orders/{order_id}", response_model=Order)
def get_order(order_id: str):
    """Get a specific order"""
    order = next((order for order in orders if order["id"] == order_id), None)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order

@app.get("/api/demand", response_model=List[DemandForecast])
def get_demand_forecasts():
    """Get demand forecasts"""
    return demand_forecasts

@app.get("/api/backlog", response_model=List[BacklogItem])
def get_backlog():
    """Get backlog items with purchase order status"""
    # Add has_purchase_order flag to each backlog item
    result = []
    for item in backlog_items:
        item_dict = dict(item)
        # Check if this backlog item has a purchase order
        po = next((po for po in purchase_orders if po["backlog_item_id"] == item["id"]), None)
        item_dict["has_purchase_order"] = po is not None
        # The Dashboard decides between "Create PO" and "View PO" from this id
        item_dict["purchase_order_id"] = po["id"] if po else None
        result.append(item_dict)
    return result

@app.get("/api/dashboard/summary")
def get_dashboard_summary(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = MONTH_QUERY
):
    """Get summary statistics for dashboard with optional filtering"""
    # Filter inventory
    filtered_inventory = apply_filters(inventory_items, warehouse, category)

    # Filter orders
    filtered_orders = apply_filters(orders, warehouse, category, status)
    filtered_orders = filter_by_month(filtered_orders, month)

    total_inventory_value = sum(item["quantity_on_hand"] * item["unit_cost"] for item in filtered_inventory)
    low_stock_items = len([item for item in filtered_inventory if item["quantity_on_hand"] <= item["reorder_point"]])
    pending_orders = len([order for order in filtered_orders if order["status"] in ["Processing", "Backordered"]])
    total_backlog_items = len(backlog_items)

    return {
        "total_inventory_value": round(total_inventory_value, 2),
        "low_stock_items": low_stock_items,
        "pending_orders": pending_orders,
        "total_backlog_items": total_backlog_items,
        "total_orders_value": round(sum(order["total_value"] for order in filtered_orders), 2)
    }

@app.get("/api/spending/summary")
def get_spending_summary():
    """Get spending summary statistics"""
    return spending_summary

@app.get("/api/spending/monthly")
def get_monthly_spending():
    """Get monthly spending breakdown"""
    return monthly_spending

@app.get("/api/spending/categories")
def get_category_spending():
    """Get spending by category"""
    return category_spending

@app.get("/api/spending/transactions")
def get_recent_transactions():
    """Get recent transactions"""
    return recent_transactions

@app.get("/api/reports/quarterly")
def get_quarterly_reports(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = MONTH_QUERY
):
    """Get quarterly performance reports (honours the same filters as /api/orders)"""
    # Calculate quarterly statistics from the filtered orders
    quarters = {}
    filtered_orders = filter_by_month(apply_filters(orders, warehouse, category, status), month)

    for order in filtered_orders:
        order_date = order.get('order_date', '')
        # Same derivation as the month filter
        quarter = quarter_of(order_date)
        if quarter is None:
            continue

        if quarter not in quarters:
            quarters[quarter] = {
                'quarter': quarter,
                'total_orders': 0,
                'total_revenue': 0,
                'delivered_orders': 0,
                'avg_order_value': 0
            }

        quarters[quarter]['total_orders'] += 1
        quarters[quarter]['total_revenue'] += order.get('total_value', 0)
        if order.get('status') == 'Delivered':
            quarters[quarter]['delivered_orders'] += 1

    # Calculate averages and fulfillment rate
    result = []
    for q, data in quarters.items():
        if data['total_orders'] > 0:
            data['avg_order_value'] = round(data['total_revenue'] / data['total_orders'], 2)
            data['fulfillment_rate'] = round((data['delivered_orders'] / data['total_orders']) * 100, 1)
        result.append(data)

    # Sort by quarter
    result.sort(key=lambda x: x['quarter'])
    return result

@app.get("/api/reports/monthly-trends")
def get_monthly_trends(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = MONTH_QUERY
):
    """Get month-over-month trends (honours the same filters as /api/orders)"""
    months = {}
    filtered_orders = filter_by_month(apply_filters(orders, warehouse, category, status), month)

    for order in filtered_orders:
        order_date = order.get('order_date', '')
        if not order_date:
            continue

        # Extract month (format: YYYY-MM-DD)
        order_month = order_date[:7]  # Gets YYYY-MM

        if order_month not in months:
            months[order_month] = {
                'month': order_month,
                'order_count': 0,
                'revenue': 0,
                'delivered_count': 0
            }

        months[order_month]['order_count'] += 1
        months[order_month]['revenue'] += order.get('total_value', 0)
        if order.get('status') == 'Delivered':
            months[order_month]['delivered_count'] += 1

    # Convert to list and sort
    result = list(months.values())
    result.sort(key=lambda x: x['month'])
    return result

@app.get("/api/restocking/recommendations", response_model=RestockRecommendation)
def get_restock_recommendations(budget: float = Query(0, ge=0, allow_inf_nan=False)):
    """Recommend items to restock within a budget, highest priority first."""
    candidates = restock_candidates()
    total_needed = sum(c['shortfall'] * c['unit_cost'] for c in candidates)

    # Priority = value of the shortfall, boosted for rising demand and damped for falling demand
    candidates.sort(
        key=lambda c: c['shortfall'] * c['unit_cost'] * TREND_WEIGHT.get(c['trend'], 1.0),
        reverse=True,
    )

    remaining = budget
    items = []
    for c in candidates:
        # Buy as many units of the shortfall as the remaining budget allows. An item that
        # cannot afford even one unit is skipped, but cheaper lower-priority items may still fit.
        quantity = min(c['shortfall'], int(remaining // c['unit_cost']))
        if quantity <= 0:
            continue
        item = to_restock_item(c, c['shortfall'], quantity)
        remaining -= item['line_total']
        items.append(item)

    total_cost = round(sum(i['line_total'] for i in items), 2)
    return {
        'budget': budget,
        'items': items,
        'total_cost': total_cost,
        'remaining_budget': round(budget - total_cost, 2),
        'total_needed_cost': round(total_needed, 2),
    }

@app.post("/api/restocking/orders", response_model=SubmittedOrder, status_code=201)
def create_restock_order(request: CreateRestockOrderRequest):
    """Submit a restocking order. Prices and lead times are recomputed server-side."""
    # Held for the whole validate-then-append sequence so two concurrent requests cannot
    # both pass the shortfall check against the same remaining quantity.
    with create_lock:
        return _create_restock_order_locked(request)

def _create_restock_order_locked(request: CreateRestockOrderRequest):
    forecasts = {f['item_sku']: f for f in demand_forecasts if f.get('unit_cost') is not None}

    items = []
    for line in request.items:
        forecast = forecasts.get(line.sku)
        if not forecast:
            raise HTTPException(status_code=422, detail=f"Unknown or unpriced SKU: {line.sku}")
        shortfall = remaining_shortfall(forecast)
        if line.quantity > shortfall:
            raise HTTPException(
                status_code=422,
                detail=f"Quantity {line.quantity} exceeds remaining shortfall {shortfall} for {line.sku}",
            )
        items.append(to_restock_item(forecast, shortfall, line.quantity))

    total_cost = round(sum(i['line_total'] for i in items), 2)
    if total_cost > request.budget + 0.01:
        raise HTTPException(status_code=422, detail="Order total exceeds the stated budget")

    # The order arrives when its slowest line arrives
    lead_time_days = max(i['lead_time_days'] for i in items)
    now = datetime.now()
    order_seq = next_id('restock')
    order = {
        'id': str(order_seq),
        'order_number': f"RST-{now.year}-{order_seq:04d}",
        'items': items,
        'total_cost': total_cost,
        'budget': request.budget,
        'order_date': now.isoformat(timespec='seconds'),
        'lead_time_days': lead_time_days,
        'expected_delivery': (now + timedelta(days=lead_time_days)).isoformat(timespec='seconds'),
        'status': 'Submitted',
    }
    submitted_orders.append(order)
    return order

@app.get("/api/restocking/orders", response_model=List[SubmittedOrder])
def get_submitted_orders():
    """Get submitted restocking orders, newest first."""
    return list(reversed(submitted_orders))

@app.get("/api/tasks", response_model=List[Task])
def get_tasks():
    """Get tasks created through the API, newest first."""
    return list(reversed(tasks))

@app.post("/api/tasks", response_model=Task, status_code=201)
def create_task(request: CreateTaskRequest):
    """Create a task."""
    with create_lock:
        task = {
            'id': next_id('task'),
            'title': request.title,
            'priority': request.priority,
            'dueDate': request.dueDate,
            'status': 'pending',
        }
        tasks.append(task)
    return task

def find_task(task_id: int) -> dict:
    task = next((t for t in tasks if t['id'] == task_id), None)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task

@app.patch("/api/tasks/{task_id}", response_model=Task)
def toggle_task(task_id: int):
    """Toggle a task between pending and completed."""
    task = find_task(task_id)
    task['status'] = 'completed' if task['status'] == 'pending' else 'pending'
    return task

@app.delete("/api/tasks/{task_id}")
def delete_task(task_id: int):
    """Delete a task."""
    tasks.remove(find_task(task_id))
    return {"message": "Task deleted"}

@app.post("/api/purchase-orders", response_model=PurchaseOrder, status_code=201)
def create_purchase_order(request: CreatePurchaseOrderRequest):
    """Create a purchase order for a backlog item (one per item)."""
    # Lock covers the duplicate check and the append so concurrent requests can't both pass it
    with create_lock:
        return _create_purchase_order_locked(request)

def _create_purchase_order_locked(request: CreatePurchaseOrderRequest):
    if not any(b["id"] == request.backlog_item_id for b in backlog_items):
        raise HTTPException(status_code=404, detail="Backlog item not found")
    if any(po["backlog_item_id"] == request.backlog_item_id for po in purchase_orders):
        raise HTTPException(status_code=409, detail="A purchase order already exists for this backlog item")

    po = {
        "id": str(next_id('purchase_order')),
        **request.model_dump(),
        "status": "Pending",
        "created_date": datetime.now().isoformat(timespec='seconds'),
    }
    purchase_orders.append(po)
    return po

@app.get("/api/purchase-orders/{backlog_item_id}", response_model=PurchaseOrder)
def get_purchase_order_by_backlog_item(backlog_item_id: str):
    """Get the purchase order for a backlog item."""
    po = next((po for po in purchase_orders if po["backlog_item_id"] == backlog_item_id), None)
    if not po:
        raise HTTPException(status_code=404, detail="Purchase order not found")
    return po

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
