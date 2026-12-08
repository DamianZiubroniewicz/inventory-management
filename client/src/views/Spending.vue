<template>
  <div class="spending">
    <div class="page-header">
      <h2>{{ t('finance.title') }}</h2>
      <p>{{ t('finance.description') }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else>
      <!-- Revenue & Financial KPIs -->
      <div class="stats-grid-finance">
        <div class="stat-card revenue-card">
          <div class="stat-label">{{ t('finance.totalRevenue') }}</div>
          <div class="stat-value">{{ formatCurrency(revenueMetrics.totalRevenue) }}</div>
          <div class="stat-meta">{{ t('finance.fromOrders', { count: revenueMetrics.orderCount }) }}</div>
        </div>
        <div class="stat-card cost-card">
          <div class="stat-label">{{ t('finance.totalCosts') }}</div>
          <div class="stat-value">{{ formatCurrency(totalCosts) }}</div>
          <div class="stat-meta">{{ t('finance.costBreakdown') }}</div>
        </div>
        <div class="stat-card profit-card">
          <div class="stat-label">{{ t('finance.netProfit') }}</div>
          <div class="stat-value">{{ formatCurrency(netProfit) }}</div>
          <div class="stat-meta">{{ profitMargin }}% {{ t('finance.margin') }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('finance.avgOrderValue') }}</div>
          <div class="stat-value">{{ formatCurrency(revenueMetrics.avgOrderValue) }}</div>
          <div class="stat-meta">{{ t('finance.perOrderRevenue') }}</div>
        </div>
      </div>

      <div v-if="showCostNote" class="filter-note">{{ t('finance.notes.costsNoDimension') }}</div>

      <!-- Monthly Revenue vs Cost Chart -->
      <div class="card chart-card">
        <div class="card-header">
          <h3 class="card-title">{{ t('finance.revenueVsCosts.title') }}</h3>
          <div class="chart-legend">
            <span class="legend-item"><span class="legend-dot revenue-color"></span>{{ t('finance.revenueVsCosts.revenue') }}</span>
            <span class="legend-item"><span class="legend-dot cost-color"></span>{{ t('finance.revenueVsCosts.costs') }}</span>
          </div>
        </div>
        <div class="chart-container">
          <div class="bar-chart">
            <div class="y-axis">
              <span v-for="tick in revenueAxisTicks" :key="tick.key">{{ formatCompact(tick.value) }}</span>
            </div>
            <div class="chart-area">
              <div v-for="month in monthlyRevenue" :key="month.month" class="bar-group-revenue">
                <div class="revenue-bars">
                  <div class="revenue-bar" :style="{ height: getRevenueBarHeight(month.revenue) + '%' }" :title="`${t('finance.revenueVsCosts.revenue')}: ${formatCurrency(month.revenue)}`"></div>
                  <div class="cost-bar" :style="{ height: getRevenueBarHeight(month.costs) + '%' }" :title="`${t('finance.revenueVsCosts.costs')}: ${formatCurrency(month.costs)}`"></div>
                </div>
                <span class="bar-label">{{ translateMonth(month.month) }}</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Monthly Cost Flow Chart -->
      <div class="card chart-card">
        <div class="card-header">
          <h3 class="card-title">{{ t('finance.monthlyCostFlow.title') }}</h3>
          <div class="chart-legend">
            <span class="legend-item"><span class="legend-dot procurement"></span>{{ t('finance.monthlyCostFlow.procurement') }}</span>
            <span class="legend-item"><span class="legend-dot operational"></span>{{ t('finance.monthlyCostFlow.operational') }}</span>
            <span class="legend-item"><span class="legend-dot labor"></span>{{ t('finance.monthlyCostFlow.labor') }}</span>
            <span class="legend-item"><span class="legend-dot overhead"></span>{{ t('finance.monthlyCostFlow.overhead') }}</span>
          </div>
        </div>
        <div class="chart-container">
          <div class="bar-chart">
            <div class="y-axis">
              <span v-for="tick in costAxisTicks" :key="tick.key">{{ formatCompact(tick.value) }}</span>
            </div>
            <div class="chart-area">
              <div v-for="month in monthlySpending" :key="month.month" class="bar-group">
                <div
                  class="stacked-bar"
                  role="button"
                  tabindex="0"
                  :aria-label="`${t('common.viewDetails')}: ${translateMonth(month.month)}`"
                  @click="showCostDetail(month)"
                  @keydown.enter.prevent="showCostDetail(month)"
                  @keydown.space.prevent="showCostDetail(month)"
                >
                  <div class="bar-segment procurement" :style="{ height: getBarHeight(month.procurement) + '%' }" :title="`${t('finance.monthlyCostFlow.procurement')}: ${formatCurrency(month.procurement)}`"></div>
                  <div class="bar-segment operational" :style="{ height: getBarHeight(month.operational) + '%' }" :title="`${t('finance.monthlyCostFlow.operational')}: ${formatCurrency(month.operational)}`"></div>
                  <div class="bar-segment labor" :style="{ height: getBarHeight(month.labor) + '%' }" :title="`${t('finance.monthlyCostFlow.labor')}: ${formatCurrency(month.labor)}`"></div>
                  <div class="bar-segment overhead" :style="{ height: getBarHeight(month.overhead) + '%' }" :title="`${t('finance.monthlyCostFlow.overhead')}: ${formatCurrency(month.overhead)}`"></div>
                </div>
                <span class="bar-label">{{ translateMonth(month.month) }}</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <div class="two-column-grid">
        <!-- Category Spending Breakdown -->
        <div class="card">
          <div class="card-header">
            <h3 class="card-title">{{ t('finance.categorySpending.title') }}</h3>
          </div>
          <div v-if="showCategoryNote" class="filter-note">{{ t('finance.notes.categoryNoPeriod') }}</div>
          <div class="category-list">
            <div v-for="category in categorySpending" :key="category.category" class="category-item">
              <div class="category-info">
                <div class="category-name">{{ translateCategory(category.category) }}</div>
                <div class="category-amount">{{ formatCurrency(category.amount) }}</div>
              </div>
              <div class="category-bar-container">
                <div class="category-bar" :style="{ width: category.percentage + '%' }"></div>
              </div>
              <div class="category-meta">
                <span class="percentage">{{ category.percentage }}% {{ t('finance.categorySpending.ofTotal') }}</span>
                <span class="change" :class="{ positive: category.change > 0, negative: category.change < 0 }">
                  {{ category.change > 0 ? '+' : '' }}{{ category.change }}%
                </span>
              </div>
            </div>
          </div>
        </div>

        <!-- Recent Transactions -->
        <div class="card transactions-card">
          <div class="card-header">
            <h3 class="card-title">{{ t('finance.transactions.title') }}</h3>
          </div>
          <div class="transactions-table-container">
            <table class="transactions-table">
              <thead>
                <tr>
                  <th>{{ t('finance.transactions.id') }}</th>
                  <th>{{ t('finance.transactions.description') }}</th>
                  <th>{{ t('finance.transactions.vendor') }}</th>
                  <th>{{ t('finance.transactions.date') }}</th>
                  <th class="text-right">{{ t('finance.transactions.amount') }}</th>
                </tr>
              </thead>
              <tbody>
                <tr v-if="recentTransactions.length === 0">
                  <td colspan="5" class="empty-cell">{{ t('finance.transactions.empty') }}</td>
                </tr>
                <tr v-for="transaction in recentTransactions" :key="transaction.id">
                  <td class="transaction-id">{{ transaction.id.toString().padStart(3, '0') }}</td>
                  <td class="transaction-description">{{ transaction.description }}</td>
                  <td class="transaction-vendor">{{ transaction.vendor }}</td>
                  <td class="transaction-date">{{ formatDateShort(transaction.date) }}</td>
                  <td class="transaction-amount text-right">{{ formatCurrency(transaction.amount) }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>

    <CostDetailModal
      :is-open="showCostModal"
      :cost-data="selectedCostData"
      @close="showCostModal = false"
    />
  </div>
</template>

<script>
import { ref, onMounted, watch, computed } from 'vue'
import { api } from '../api'
import { useFilters } from '../composables/useFilters'
import { useI18n } from '../composables/useI18n'
import { formatCurrency as formatCurrencyUtil, convertAmount } from '../utils/currency'
import CostDetailModal from '../components/CostDetailModal.vue'

export default {
  name: 'Spending',
  components: {
    CostDetailModal
  },
  setup() {
    const { t, currentCurrency, currentLocale } = useI18n()
    const loading = ref(true)
    const error = ref(null)
    const allMonthlySpending = ref([])
    const allCategorySpending = ref([])
    const allTransactions = ref([])
    const summaryData = ref({})
    const allOrders = ref([])

    // Modal state
    const showCostModal = ref(false)
    const selectedCostData = ref(null)

    // Use shared filters
    const { selectedPeriod, selectedLocation, selectedCategory, selectedStatus, getCurrentFilters } = useFilters()

    const MONTH_NAMES = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

    // Safe 'YYYY-MM' key from a date string; null when the value is not a valid date.
    // Slicing the string avoids timezone shifts and never throws on bad input.
    const monthKey = (value) => {
      const key = String(value ?? '').slice(0, 7)
      return /^\d{4}-(0[1-9]|1[0-2])$/.test(key) ? key : null
    }

    const periodActive = computed(() => selectedPeriod.value !== 'all')

    // Month name (Jan..Dec) of the selected period, or null for 'all'
    const selectedMonthName = computed(() => {
      if (!periodActive.value) return null
      const key = monthKey(selectedPeriod.value)
      return key ? MONTH_NAMES[parseInt(key.slice(5), 10) - 1] : null
    })

    // Cost data has no warehouse/category/status dimension: tell the user instead of ignoring silently
    const showCostNote = computed(() =>
      selectedLocation.value !== 'all' || selectedCategory.value !== 'all' || selectedStatus.value !== 'all'
    )
    // Category totals are not dated, so they cannot follow the period filter
    const showCategoryNote = computed(() => periodActive.value)

    // Monthly cost chart always shows all months (not filtered)
    const monthlySpending = computed(() => allMonthlySpending.value)

    // Months included in the summary KPIs
    const filteredMonthlySpending = computed(() => {
      if (!periodActive.value) return allMonthlySpending.value
      return allMonthlySpending.value.filter(m => m.month === selectedMonthName.value)
    })

    const categorySpending = computed(() => allCategorySpending.value)

    const recentTransactions = computed(() => {
      if (!periodActive.value) return allTransactions.value
      return allTransactions.value.filter(tx => monthKey(tx.date) === selectedPeriod.value)
    })

    const summary = computed(() => {
      // A month without data yields zeros (no fallback to the full-year summary)
      if (!periodActive.value && filteredMonthlySpending.value.length === 0) {
        return summaryData.value
      }

      const totals = filteredMonthlySpending.value.reduce((acc, month) => ({
        procurement: acc.procurement + month.procurement,
        operational: acc.operational + month.operational,
        labor: acc.labor + month.labor,
        overhead: acc.overhead + month.overhead
      }), { procurement: 0, operational: 0, labor: 0, overhead: 0 })

      return {
        total_procurement_cost: totals.procurement,
        total_operational_cost: totals.operational,
        total_labor_cost: totals.labor,
        total_overhead: totals.overhead
      }
    })

    // Orders are already filtered by warehouse/category/status server-side;
    // the period is applied client-side so the monthly chart can still show every month.
    const filteredOrders = computed(() => {
      if (!periodActive.value) return allOrders.value
      return allOrders.value.filter(order => monthKey(order.order_date) === selectedPeriod.value)
    })

    const revenueMetrics = computed(() => {
      // Round USD once so every page converts the same whole-dollar figure to yen
      const totalRevenue = Math.round(filteredOrders.value.reduce((sum, order) => sum + (order.total_value || 0), 0))
      const orderCount = filteredOrders.value.length
      const avgOrderValue = orderCount > 0 ? totalRevenue / orderCount : 0
      return { totalRevenue, orderCount, avgOrderValue }
    })

    const totalCosts = computed(() => {
      const s = summary.value || {}
      return (s.total_procurement_cost || 0) + (s.total_operational_cost || 0) +
             (s.total_labor_cost || 0) + (s.total_overhead || 0)
    })

    const netProfit = computed(() => revenueMetrics.value.totalRevenue - totalCosts.value)

    const profitMargin = computed(() => {
      if (revenueMetrics.value.totalRevenue === 0) return '0.0'
      return ((netProfit.value / revenueMetrics.value.totalRevenue) * 100).toFixed(1)
    })

    // Monthly revenue data for chart (orders with invalid dates are skipped)
    const monthlyRevenue = computed(() => {
      const revenueByMonth = MONTH_NAMES.map(month => ({ month, revenue: 0, costs: 0 }))

      allOrders.value.forEach(order => {
        const key = monthKey(order.order_date)
        if (key) revenueByMonth[parseInt(key.slice(5), 10) - 1].revenue += order.total_value || 0
      })

      allMonthlySpending.value.forEach(spending => {
        const monthIndex = MONTH_NAMES.indexOf(spending.month)
        if (monthIndex >= 0) {
          revenueByMonth[monthIndex].costs = spending.procurement + spending.operational + spending.labor + spending.overhead
        }
      })

      return revenueByMonth
    })

    // Round a maximum up to a "nice" 1/2/5 x 10^n value so axis ticks are clean numbers
    const niceMax = (max) => {
      if (!(max > 0)) return 0
      const pow = Math.pow(10, Math.floor(Math.log10(max)))
      const f = max / pow
      const nice = f <= 1 ? 1 : f <= 2 ? 2 : f <= 5 ? 5 : 10
      return nice * pow
    }

    // Five ticks from max down to 0 (matches the top-to-bottom axis layout)
    const buildTicks = (max) => [1, 0.75, 0.5, 0.25, 0].map(f => ({ key: f, value: max * f }))

    const revenueChartMax = computed(() =>
      niceMax(Math.max(0, ...monthlyRevenue.value.map(m => Math.max(m.revenue, m.costs))))
    )
    const costChartMax = computed(() =>
      niceMax(Math.max(0, ...allMonthlySpending.value.map(m => m.procurement + m.operational + m.labor + m.overhead)))
    )
    const revenueAxisTicks = computed(() => buildTicks(revenueChartMax.value))
    const costAxisTicks = computed(() => buildTicks(costChartMax.value))

    // Orders are re-fetched when warehouse/category/status change. Period is not sent
    // (see filteredOrders). Request id guards against out-of-order responses.
    let ordersRequestId = 0
    const loadOrders = async () => {
      const id = ++ordersRequestId
      try {
        const { warehouse, category, status } = getCurrentFilters()
        const res = await api.getOrders({ warehouse, category, status })
        if (id !== ordersRequestId) return
        allOrders.value = res
        error.value = null
      } catch (err) {
        if (id !== ordersRequestId) return
        error.value = t('finance.loadError', { message: err.message })
      }
    }

    const loadData = async () => {
      try {
        loading.value = true
        const { warehouse, category, status } = getCurrentFilters()
        const [summaryRes, monthlyRes, categoryRes, transactionsRes, ordersRes] = await Promise.all([
          api.getSpendingSummary(),
          api.getMonthlySpending(),
          api.getCategorySpending(),
          api.getTransactions(),
          api.getOrders({ warehouse, category, status })
        ])

        summaryData.value = summaryRes
        allMonthlySpending.value = monthlyRes
        allCategorySpending.value = categoryRes
        allTransactions.value = transactionsRes
        allOrders.value = ordersRes
      } catch (err) {
        error.value = t('finance.loadError', { message: err.message })
      } finally {
        loading.value = false
      }
    }

    // Revenue follows warehouse/category/status (server-side); period is handled by computeds
    watch([selectedLocation, selectedCategory, selectedStatus], () => {
      if (!loading.value) loadOrders()
    })

    // Sign goes before the symbol ('-$1,370,000'); the util is fed the absolute value
    const formatCurrency = (value) => {
      const n = Number(value) || 0
      const text = formatCurrencyUtil(Math.abs(n), currentCurrency.value)
      return n < 0 && /[1-9]/.test(text) ? `-${text}` : text
    }

    // Compact axis label (K / M) in the active currency; JPY values are converted first
    const formatCompact = (value) => {
      const converted = convertAmount(value, currentCurrency.value)
      const symbol = currentCurrency.value === 'JPY' ? '¥' : '$'
      // Same compact style in both currencies, with locale grouping (e.g. ¥1,500M)
      const trim = (n) => (Math.round(n * 10) / 10).toLocaleString(currentLocale.value === 'ja' ? 'ja-JP' : 'en-US')
      if (converted >= 1e6) return `${symbol}${trim(converted / 1e6)}M`
      if (converted >= 1e3) return `${symbol}${trim(converted / 1e3)}K`
      return `${symbol}${Math.round(converted)}`
    }

    // Bar heights scale to the chart max; guard against an empty dataset (max 0)
    const getBarHeight = (value) => {
      const max = costChartMax.value
      return max > 0 ? (value / max) * 100 : 0
    }

    const getRevenueBarHeight = (value) => {
      const max = revenueChartMax.value
      return max > 0 ? (value / max) * 100 : 0
    }

    const dateLocale = computed(() => (currentLocale.value === 'ja' ? 'ja-JP' : 'en-US'))

    // Locale-aware short date; returns an em dash for invalid dates
    const formatDateShort = (dateString) => {
      const date = new Date(dateString)
      if (isNaN(date.getTime())) return '—'
      return date.toLocaleDateString(dateLocale.value, { year: '2-digit', month: '2-digit', day: '2-digit' })
    }

    const translateMonth = (month) => {
      const monthMap = {
        'Jan': t('months.jan'),
        'Feb': t('months.feb'),
        'Mar': t('months.mar'),
        'Apr': t('months.apr'),
        'May': t('months.may'),
        'Jun': t('months.jun'),
        'Jul': t('months.jul'),
        'Aug': t('months.aug'),
        'Sep': t('months.sep'),
        'Oct': t('months.oct'),
        'Nov': t('months.nov'),
        'Dec': t('months.dec')
      }
      return monthMap[month] || month
    }

    const translateCategory = (category) => {
      // First try spending categories
      const spendingCategoryMap = {
        'Raw Materials': t('spendingCategories.rawMaterials'),
        'Components': t('spendingCategories.components'),
        'Equipment': t('spendingCategories.equipment'),
        'Consumables': t('spendingCategories.consumables')
      }

      // Then try product categories
      const productCategoryMap = {
        'Circuit Boards': t('categories.circuitBoards'),
        'Sensors': t('categories.sensors'),
        'Actuators': t('categories.actuators'),
        'Controllers': t('categories.controllers'),
        'Power Supplies': t('categories.powerSupplies')
      }

      return spendingCategoryMap[category] || productCategoryMap[category] || category
    }

    const showCostDetail = (monthData) => {
      selectedCostData.value = monthData
      showCostModal.value = true
    }

    onMounted(loadData)

    return {
      t,
      loading,
      error,
      summary,
      monthlySpending,
      categorySpending,
      recentTransactions,
      revenueMetrics,
      totalCosts,
      netProfit,
      profitMargin,
      monthlyRevenue,
      formatCurrency,
      formatCompact,
      revenueAxisTicks,
      costAxisTicks,
      showCostNote,
      showCategoryNote,
      getBarHeight,
      getRevenueBarHeight,
      formatDateShort,
      translateMonth,
      translateCategory,
      showCostModal,
      selectedCostData,
      showCostDetail
    }
  }
}
</script>

<style scoped>
.stat-change {
  margin-top: 0.75rem;
  font-size: 0.875rem;
  display: flex;
  align-items: center;
  gap: 0.25rem;
}

.stat-change.positive {
  color: var(--success);
}

.stat-change.negative {
  color: var(--danger);
}

.change-icon {
  font-weight: 700;
  font-size: 1rem;
}

.chart-card {
  margin-bottom: 1.75rem;
}

.chart-legend {
  display: flex;
  flex-wrap: wrap;
  gap: 1.5rem;
  font-size: 0.875rem;
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  color: var(--text-muted);
}

.legend-dot {
  width: 12px;
  height: 12px;
  border-radius: 3px;
}

.legend-dot.procurement { background: var(--accent); }
.legend-dot.operational { background: var(--info); }
.legend-dot.labor { background: var(--success); }
.legend-dot.overhead { background: var(--warning); }
.legend-dot.revenue-color { background: var(--accent); }
.legend-dot.cost-color { background: var(--danger); }

.stats-grid-finance {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(240px, 100%), 1fr));
  gap: 1.5rem;
  margin-bottom: 2rem;
}

.revenue-card {
  border-left: 4px solid var(--accent);
}

.cost-card {
  border-left: 4px solid var(--danger);
}

.profit-card {
  border-left: 4px solid var(--accent);
}

.stat-meta {
  margin-top: 0.5rem;
  font-size: 0.813rem;
  color: var(--text-muted);
}

.bar-group-revenue {
  min-width: 56px;
  display: flex;
  flex-direction: column;
  align-items: center;
  flex: 1;
  height: 100%;
}

.revenue-bars {
  width: 100%;
  max-width: 80px;
  display: flex;
  gap: 6px;
  justify-content: center;
  align-items: flex-end;
  height: 100%;
  padding-bottom: 2rem;
}

.revenue-bar, .cost-bar {
  width: 50%;
  max-width: 30px;
  border-radius: 6px 6px 0 0;
  transition: all 0.3s ease;
  cursor: pointer;
  min-height: 4px;
}

.revenue-bar {
  background: var(--accent);
}

.cost-bar {
  background: var(--danger);
}

.revenue-bar:hover, .cost-bar:hover {
  opacity: 0.8;
  transform: scaleY(1.05);
}

.chart-container {
  padding: 1.5rem 0;
}

.stacked-bar:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}

.bar-chart {
  min-width: 0;
  display: flex;
  gap: 1.5rem;
  height: 350px;
}

.y-axis {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding-right: 1rem;
  /* Reserve the bar group's bottom space (2rem padding + month label row) so the "$0" tick
     lines up with the bar baseline instead of the month labels. */
  padding-bottom: calc(2rem + 22px);
  font-size: 0.75rem;
  color: var(--text-muted);
  border-right: 1px solid var(--border);
}

.chart-area {
  flex: 1;
  min-width: 0;
  /* Scroll inside the chart instead of widening the page */
  overflow-x: auto;
  display: flex;
  align-items: flex-end;
  justify-content: space-around;
  gap: 0.5rem;
}

.bar-group {
  min-width: 44px;
  display: flex;
  flex-direction: column;
  align-items: center;
  flex: 1;
  height: 100%;
}

.stacked-bar {
  width: 100%;
  max-width: 60px;
  display: flex;
  flex-direction: column-reverse;
  align-items: stretch;
  height: 100%;
  padding-bottom: 2rem;
  cursor: pointer;
  transition: opacity 0.2s ease;
}

.stacked-bar:hover {
  opacity: 0.85;
}

.bar-segment {
  width: 100%;
  transition: all 0.3s ease;
  cursor: pointer;
  display: block;
}

.bar-segment:first-child {
  border-radius: 0 0 6px 6px;
}

.bar-segment:last-child {
  border-radius: 6px 6px 0 0;
}

.bar-segment.procurement { background: var(--accent); }
.bar-segment.operational { background: var(--info); }
.bar-segment.labor { background: var(--success); }
.bar-segment.overhead { background: var(--warning); }

.bar-segment:hover {
  opacity: 0.8;
}

.bar-label {
  margin-top: 0.5rem;
  font-size: 0.75rem;
  font-weight: 600;
  color: var(--text-muted);
}

.two-column-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(450px, 100%), 1fr));
  gap: 1.75rem;
}

.category-list {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}

.category-item {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.category-info {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.category-name {
  font-weight: 600;
  color: var(--text);
}

.category-amount {
  font-weight: 700;
  color: var(--accent);
  font-size: 1.125rem;
}

.category-bar-container {
  width: 100%;
  height: 8px;
  background: var(--surface-2);
  border-radius: 4px;
  overflow: hidden;
}

.category-bar {
  height: 100%;
  background: linear-gradient(90deg, var(--accent) 0%, var(--accent-hover) 100%);
  border-radius: 4px;
  transition: width 0.6s ease;
}

.category-meta {
  display: flex;
  justify-content: space-between;
  font-size: 0.813rem;
}

.percentage {
  color: var(--text-muted);
}

.change {
  font-weight: 600;
}

.change.positive {
  color: var(--success);
}

.change.negative {
  color: var(--danger);
}

.transactions-card {
  display: flex;
  flex-direction: column;
}

.transactions-table-container {
  overflow-x: auto;
  overflow-y: auto;
  max-height: 400px;
}

.transactions-table {
  width: 100%;
  border-collapse: collapse;
}

.transactions-table thead {
  position: sticky;
  top: 0;
  background: var(--surface-2);
  z-index: 1;
}

.transactions-table th {
  text-align: left;
  padding: 0.625rem 0.75rem;
  font-weight: 600;
  color: var(--text);
  font-size: 0.75rem;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  border-bottom: 1px solid var(--border);
}

.transactions-table th.text-right {
  text-align: right;
}

.transactions-table td {
  padding: 0.75rem 0.75rem;
  border-bottom: 1px solid var(--surface-2);
  font-size: 0.875rem;
}

.transactions-table tbody tr {
  transition: background-color 0.15s ease;
}

.transactions-table tbody tr:hover {
  background: var(--surface-2);
}

.empty-cell {
  text-align: center;
  color: var(--text-muted);
  padding: 2rem 0.75rem;
}

.filter-note {
  margin-bottom: 1rem;
  padding: 0.5rem 0.75rem;
  font-size: 0.813rem;
  color: var(--text-muted);
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: 6px;
}

.transaction-id {
  color: var(--text-muted);
  font-weight: 500;
  font-family: 'Monaco', 'Courier New', monospace;
  font-size: 0.813rem;
}

.transaction-description {
  color: var(--text);
  font-weight: 500;
}

.transaction-vendor {
  color: var(--text-muted);
}

.transaction-date {
  color: var(--text-muted);
  font-size: 0.813rem;
}

.transaction-amount {
  font-weight: 700;
  color: var(--text);
}

.text-right {
  text-align: right;
}
</style>

<style scoped>
@media (max-width: 640px) {
  .bar-chart { gap: 0.75rem; }
  .y-axis { padding-right: 0.5rem; }
  .chart-legend { gap: 0.75rem; }
  .stats-grid-finance { grid-template-columns: repeat(auto-fit, minmax(min(240px, 100%), 1fr)); }
}
</style>
