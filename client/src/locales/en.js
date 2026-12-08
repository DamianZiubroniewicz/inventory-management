export default {
  // Navigation
  nav: {
    overview: 'Overview',
    inventory: 'Inventory',
    orders: 'Orders',
    restocking: 'Restocking',
    finance: 'Finance',
    demandForecast: 'Demand Forecast',
    reports: 'Reports',
    companyName: 'Catalyst Components',
    subtitle: 'Inventory Management System'
  },

  // App shell (header, menus, dialogs)
  shell: {
    openMenu: 'Open navigation menu',
    closeMenu: 'Close navigation menu',
    mainNavigation: 'Main navigation',
    resetFilters: 'Reset all filters',
    filters: 'Filters',
    languageMenu: 'Change language',
    profileMenu: 'Account menu',
    closeDialog: 'Close dialog',
    deleteTask: 'Delete task',
    noDueDate: 'No due date',
    openTasks: '{count} open',
    logoutNotice: 'Logout is not available in this demo. A real app would end the session here.',
    dismiss: 'Dismiss'
  },

  // Dashboard
  dashboard: {
    title: 'Overview',
    kpi: {
      title: 'Key Performance Indicators',
      inventoryTurnover: 'Inventory Turnover Rate',
      ordersFulfilled: 'Orders Fulfilled',
      orderFillRate: 'Order Fill Rate',
      revenue: 'Revenue (Orders)',
      revenueYTD: 'Revenue (Orders) YTD',
      revenueMTD: 'Revenue (Orders) MTD',
      avgProcessingTime: 'Avg Processing Time (Days)',
      goal: 'Goal'
    },
    summary: {
      title: 'Summary'
    },
    orderHealth: {
      title: 'Order Health',
      totalOrders: 'Total Orders',
      revenue: 'Revenue',
      avgOrderValue: 'Avg Order Value',
      onTimeRate: 'On-Time Rate',
      avgFulfillmentDays: 'Avg Fulfillment (Days)',
      total: 'Total'
    },
    ordersByMonth: {
      title: 'Orders by Month'
    },
    inventoryValue: {
      title: 'Inventory Value by Category'
    },
    inventoryShortages: {
      title: 'Inventory Shortages',
      noShortages: 'No inventory shortages - all orders can be fulfilled!',
      noData: 'No inventory data for selected filters',
      orderId: 'Order ID',
      sku: 'SKU',
      itemName: 'Item Name',
      quantityNeeded: 'Quantity Needed',
      quantityAvailable: 'Quantity Available',
      shortage: 'Shortage',
      daysDelayed: 'Days Delayed',
      priority: 'Priority',
      unitsShort: 'units short',
      days: 'days'
    },
    topProducts: {
      title: 'Top Products by Revenue',
      sku: 'SKU',
      product: 'Product',
      category: 'Category',
      warehouse: 'Warehouse',
      stockStatus: 'Stock Status',
      revenue: 'Revenue',
      unitsOrdered: 'Units Ordered',
      firstOrder: 'First Order',
      inStock: 'In Stock',
      lowStock: 'Low Stock'
    }
  },

  // Inventory
  inventory: {
    title: 'Inventory',
    description: 'Track and manage all inventory items',
    stockLevels: 'Stock Levels',
    skus: 'SKUs',
    searchPlaceholder: 'Search by item name...',
    clearSearch: 'Clear search',
    totalItems: 'Total Items',
    totalValue: 'Total Value',
    lowStockItems: 'Low Stock Items',
    warehouses: 'Warehouses',
    table: {
      sku: 'SKU',
      itemName: 'Item Name',
      name: 'Name',
      category: 'Category',
      warehouse: 'Warehouse',
      quantity: 'Quantity',
      quantityOnHand: 'Quantity on Hand',
      reorderPoint: 'Reorder Point',
      unitCost: 'Unit Cost',
      unitPrice: 'Unit Price',
      totalValue: 'Total Value',
      location: 'Location',
      status: 'Status'
    }
  },

  // Orders
  orders: {
    title: 'Orders',
    description: 'View and manage customer orders',
    allOrders: 'All Orders',
    totalOrders: 'Total Orders',
    totalRevenue: 'Total Revenue',
    avgOrderValue: 'Avg Order Value',
    onTimeDelivery: 'On-Time Delivery',
    itemsCount: '{count} items',
    quantity: 'Qty',
    submittedOrders: 'Submitted Orders',
    noSubmittedOrders: 'No restocking orders have been submitted yet.',
    daysLeadTime: '{count} days',
    table: {
      leadTime: 'Lead Time',
      total: 'Total',
      orderNumber: 'Order Number',
      orderId: 'Order ID',
      orderDate: 'Order Date',
      date: 'Date',
      customer: 'Customer',
      category: 'Category',
      warehouse: 'Warehouse',
      items: 'Items',
      value: 'Value',
      totalValue: 'Total Value',
      status: 'Status',
      expectedDelivery: 'Expected Delivery',
      actualDelivery: 'Actual Delivery'
    }
  },

  // Restocking
  restocking: {
    title: 'Restocking',
    description: 'Plan purchases within a budget and place a restocking order',
    budget: 'Budget',
    plannedSpend: 'Planned Spend',
    remaining: 'Remaining Budget',
    sliderLabel: 'Restocking budget',
    recommendations: 'Recommended Items',
    empty: 'No items can be restocked with the current budget. Increase the budget to see recommendations.',
    placeOrder: 'Place Order',
    submitting: 'Submitting...',
    orderPlaced: 'Order {orderNumber} placed. Lead time: {days} days.',
    viewOrders: 'View orders',
    loadError: 'Failed to load recommendations: {message}',
    orderError: 'Failed to place order: {message}',
    table: {
      sku: 'SKU',
      item: 'Item',
      trend: 'Trend',
      shortfall: 'Shortfall',
      quantity: 'Order Qty',
      unitCost: 'Unit Cost',
      lineTotal: 'Line Total',
      leadTime: 'Lead Time'
    }
  },

  // Finance/Spending
  finance: {
    title: 'Finance Dashboard',
    description: 'Track revenue, costs, and financial performance',
    totalRevenue: 'Total Revenue',
    totalCosts: 'Total Costs',
    netProfit: 'Net Profit',
    avgOrderValue: 'Avg Order Value',
    fromOrders: 'From {count} orders',
    costBreakdown: 'Procurement + Operational + Labor + Overhead',
    margin: 'margin',
    perOrderRevenue: 'Per order revenue',
    revenueVsCosts: {
      title: 'Monthly Revenue vs Costs',
      revenue: 'Revenue',
      costs: 'Total Costs'
    },
    monthlyCostFlow: {
      title: 'Monthly Cost Flow',
      procurement: 'Procurement',
      operational: 'Operational',
      labor: 'Labor',
      overhead: 'Overhead'
    },
    categorySpending: {
      title: 'Spending by Category',
      ofTotal: 'of total'
    },
    transactions: {
      title: 'Recent Transactions',
      id: 'ID',
      description: 'Description',
      vendor: 'Vendor',
      date: 'Date',
      amount: 'Amount',
      empty: 'No transactions for the selected period.'
    },
    loadError: 'Failed to load financial data: {message}',
    notes: {
      costsNoDimension: 'Cost figures cover all warehouses and categories; only revenue follows these filters.',
      categoryNoPeriod: 'Category spending covers the full year and does not follow the time period filter.',
      noData: 'No data for the selected period.'
    }
  },

  // Demand Forecast
  demand: {
    title: 'Demand Forecast',
    description: 'Analyze demand trends and forecasts',
    increasingDemand: 'Increasing Demand',
    stableDemand: 'Stable Demand',
    decreasingDemand: 'Decreasing Demand',
    itemsCount: '{count} items',
    more: 'more...',
    demandForecasts: 'Demand Forecasts',
    table: {
      sku: 'SKU',
      itemName: 'Item Name',
      currentDemand: 'Current Demand',
      forecastedDemand: 'Forecasted Demand',
      change: 'Change',
      trend: 'Trend',
      period: 'Period'
    }
  },

  // Filters
  filters: {
    timePeriod: 'Time Period',
    location: 'Location',
    category: 'Category',
    orderStatus: 'Order Status',
    all: 'All',
    allMonths: 'All Months'
  },

  // Statuses
  status: {
    delivered: 'Delivered',
    shipped: 'Shipped',
    processing: 'Processing',
    backordered: 'Backordered',
    submitted: 'Submitted',
    inStock: 'In Stock',
    lowStock: 'Low Stock',
    adequate: 'Adequate'
  },

  // Trends
  trends: {
    increasing: 'Increasing',
    stable: 'Stable',
    decreasing: 'Decreasing'
  },

  // Priority
  priority: {
    high: 'High',
    medium: 'Medium',
    low: 'Low'
  },

  // Categories
  categories: {
    circuitBoards: 'Circuit Boards',
    sensors: 'Sensors',
    actuators: 'Actuators',
    controllers: 'Controllers',
    powerSupplies: 'Power Supplies'
  },

  // Spending Categories
  spendingCategories: {
    rawMaterials: 'Raw Materials',
    components: 'Components',
    equipment: 'Equipment',
    consumables: 'Consumables'
  },

  // Warehouses
  warehouses: {
    sanFrancisco: 'San Francisco',
    london: 'London',
    tokyo: 'Tokyo'
  },

  // Months
  months: {
    jan: 'Jan',
    feb: 'Feb',
    mar: 'Mar',
    apr: 'Apr',
    may: 'May',
    jun: 'Jun',
    jul: 'Jul',
    aug: 'Aug',
    sep: 'Sep',
    oct: 'Oct',
    nov: 'Nov',
    dec: 'Dec',
    january: 'January',
    february: 'February',
    march: 'March',
    april: 'April',
    june: 'June',
    july: 'July',
    august: 'August',
    september: 'September',
    october: 'October',
    november: 'November',
    december: 'December'
  },

  // Profile Menu
  profile: {
    profileDetails: 'Profile Details',
    myTasks: 'My Tasks',
    logout: 'Logout'
  },

  // Profile Details Modal
  profileDetails: {
    title: 'Profile Details',
    email: 'Email',
    department: 'Department',
    location: 'Location',
    phone: 'Phone',
    joinDate: 'Join Date',
    employeeId: 'Employee ID',
    close: 'Close'
  },

  // Tasks Modal
  tasks: {
    title: 'My Tasks',
    taskTitle: 'Task Title',
    taskTitlePlaceholder: 'Enter task title...',
    priority: 'Priority',
    dueDate: 'Due Date',
    addTask: 'Add Task',
    noTasks: 'No tasks yet. Add your first task above!'
  },

  // Language
  language: {
    english: 'English',
    japanese: 'Japanese',
    selectLanguage: 'Select Language'
  },

  // Common
  purchaseOrder: {
    createButton: 'Create PO',
    viewButton: 'View PO',
    createTitle: 'Create Purchase Order',
    viewTitle: 'Purchase Order',
    supplier: 'Supplier Name',
    quantity: 'Quantity',
    unitCost: 'Unit Cost',
    expectedDelivery: 'Expected Delivery Date',
    notes: 'Notes (optional)',
    total: 'Total',
    status: 'Status',
    created: 'Created',
    submit: 'Create Purchase Order',
    sending: 'Creating...',
    loadError: 'Failed to load purchase order',
    createError: 'Failed to create purchase order',
    invalidQuantity: 'Quantity must be a whole number of at least 1',
    invalidCost: 'Unit cost must be 0 or more',
    required: 'This field is required'
  },

  reports: {
    title: 'Performance Reports',
    description: 'View quarterly performance metrics and monthly trends',
    loading: 'Loading reports...',
    errorPrefix: 'Failed to load reports',
    noData: 'No report data matches the selected filters',
    quarterly: {
      title: 'Quarterly Performance',
      quarter: 'Quarter',
      totalOrders: 'Total Orders',
      totalRevenue: 'Total Revenue',
      avgOrderValue: 'Avg Order Value',
      fulfillmentRate: 'Fulfillment Rate'
    },
    trend: {
      title: 'Monthly Revenue Trend'
    },
    mom: {
      title: 'Month-over-Month Analysis',
      month: 'Month',
      orders: 'Orders',
      revenue: 'Revenue',
      change: 'Change',
      growthRate: 'Growth Rate'
    },
    stats: {
      totalRevenue: 'Total Revenue (YTD)',
      avgMonthlyRevenue: 'Avg Monthly Revenue',
      totalOrders: 'Total Orders (YTD)',
      bestQuarter: 'Best Performing Quarter'
    },
    na: 'N/A'
  },

  // Strings owned by the dashboard/orders/inventory/demand views
  views: {
    dashboard: {
      actions: 'Actions',
      errorPrefix: 'Failed to load dashboard data',
      dayOne: '{count} day',
      dayOther: '{count} days'
    },
    orders: {
      errorPrefix: 'Failed to load orders',
      submittedError: 'Submitted orders could not be loaded.',
      itemsOne: '{count} item',
      itemsOther: '{count} items',
      leadDayOne: '{count} day',
      leadDayOther: '{count} days'
    },
    inventory: {
      errorPrefix: 'Failed to load inventory'
    },
    demand: {
      errorPrefix: 'Failed to load demand forecasts',
      itemsOne: '{count} item',
      itemsOther: '{count} items'
    }
  },

  // Detail modals (Backlog, Product, Inventory, Cost, Purchase Order)
  modals: {
    units: '{count} units',
    days: '{count} days',
    na: 'N/A',
    unknown: 'Unknown',
    sku: 'SKU',
    outOfStock: 'Out of Stock',
    backlog: {
      title: 'Inventory Shortage Details',
      priorityBadge: '{priority} Priority',
      shortageAmount: 'Shortage Amount',
      daysDelayed: 'Days Delayed',
      orderId: 'Order ID',
      itemSku: 'Item SKU',
      quantityNeeded: 'Quantity Needed',
      quantityAvailable: 'Quantity Available',
      expectedDate: 'Expected Date',
      status: 'Status'
    },
    product: {
      title: 'Product Details',
      category: 'Category',
      warehouse: 'Warehouse',
      unitsOrdered: 'Units Ordered',
      totalRevenue: 'Total Revenue',
      currentStock: 'Current Stock',
      reorderPoint: 'Reorder Point',
      firstOrderDate: 'First Order Date',
      stockStatus: 'Stock Status'
    },
    inventory: {
      title: 'Inventory Item Details',
      quantityOnHand: 'Quantity on Hand',
      stockLevel: 'Stock Level',
      vsReorder: 'vs. reorder point',
      category: 'Category',
      location: 'Location',
      warehouse: 'Warehouse',
      reorderPoint: 'Reorder Point',
      unitsAbove: 'Units Above Reorder Point',
      unitsBelow: 'Units Below Reorder Point',
      unitCost: 'Unit Cost',
      totalValue: 'Total Value',
      status: 'Status'
    },
    cost: {
      title: '{month} Cost Breakdown',
      totalCosts: 'Total Costs',
      procurement: 'Procurement',
      operational: 'Operational',
      labor: 'Labor',
      overhead: 'Overhead',
      ofTotal: '{percent}% of total'
    },
    po: {
      notes: 'Notes',
      notesOptional: 'Notes (optional)',
      invalidQuantity: 'Quantity must be a whole number of at least 1',
      invalidCost: 'Unit cost must be greater than 0',
      usdHint: 'Enter amount in USD (approx. {converted})',
      created: 'Purchase order created',
      alreadyExists: 'A purchase order already exists for this item. Showing it now.',
      status: {
        pending: 'Pending',
        approved: 'Approved',
        shipped: 'Shipped',
        received: 'Received',
        cancelled: 'Cancelled'
      }
    }
  },

  common: {
    loading: 'Loading...',
    error: 'Error',
    noData: 'No data available',
    viewDetails: 'View Details',
    close: 'Close',
    save: 'Save',
    cancel: 'Cancel',
    search: 'Search',
    filter: 'Filter',
    export: 'Export',
    items: 'items'
  }
}
