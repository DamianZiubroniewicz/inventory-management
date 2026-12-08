<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else>
      <div v-if="error" class="error">{{ error }}</div>

      <div v-if="confirmation" class="confirmation">
        <span>{{ t('restocking.orderPlaced', { orderNumber: confirmation.order_number, days: confirmation.lead_time_days }) }}</span>
        <router-link to="/orders" class="confirmation-link">{{ t('restocking.viewOrders') }}</router-link>
      </div>

      <div class="card slider-card">
        <label class="slider-label" for="budget-slider">{{ t('restocking.sliderLabel') }}</label>
        <input
          id="budget-slider"
          class="budget-slider"
          type="range"
          min="0"
          :max="sliderMax"
          :step="sliderStep"
          v-model.number="budget"
          @input="onBudgetInput"
        />
        <div class="slider-scale">
          <span>{{ formatCurrency(0) }}</span>
          <span>{{ formatCurrency(sliderMax) }}</span>
        </div>
      </div>

      <div class="stats-grid">
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.budget') }}</div>
          <div class="stat-value">{{ formatCurrency(budget) }}</div>
        </div>
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.plannedSpend') }}</div>
          <div class="stat-value">{{ formatCurrency(totalCost) }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.remaining') }}</div>
          <div class="stat-value">{{ formatCurrency(remainingBudget) }}</div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.recommendations') }} ({{ items.length }})</h3>
          <button class="place-order-btn" :disabled="items.length === 0 || submitting" @click="placeOrder">
            {{ submitting ? t('restocking.submitting') : t('restocking.placeOrder') }}
          </button>
        </div>
        <div v-if="items.length === 0" class="empty-state">{{ t('restocking.empty') }}</div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.item') }}</th>
                <th>{{ t('restocking.table.trend') }}</th>
                <th>{{ t('restocking.table.shortfall') }}</th>
                <th>{{ t('restocking.table.quantity') }}</th>
                <th>{{ t('restocking.table.unitCost') }}</th>
                <th>{{ t('restocking.table.lineTotal') }}</th>
                <th>{{ t('restocking.table.leadTime') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in items" :key="item.sku">
                <td><strong>{{ item.sku }}</strong></td>
                <td>{{ translateProductName(item.name) }}</td>
                <td>
                  <span :class="['badge', item.trend]">{{ trendLabel(item.trend) }}</span>
                </td>
                <td>{{ item.shortfall }}</td>
                <td>{{ item.quantity }}</td>
                <td>{{ formatCurrency(item.unit_cost) }}</td>
                <td><strong>{{ formatCurrency(item.line_total) }}</strong></td>
                <td>{{ t('orders.daysLeadTime', { count: item.lead_time_days }) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrency as formatCurrencyUtil } from '../utils/currency'

export default {
  name: 'Restocking',
  setup() {
    const { t, currentCurrency, translateProductName } = useI18n()

    const loading = ref(true)
    const submitting = ref(false)
    const error = ref(null)
    const confirmation = ref(null)

    const budget = ref(0)
    // Slider maximum comes from the API (total cost of everything needed)
    const maxBudget = ref(0)
    const items = ref([])
    const totalCost = ref(0)
    const remainingBudget = ref(0)

    // Whole-dollar max (rounded up) so the final position reaches the full needed amount;
    // min 1 keeps the slider usable before data arrives or when nothing is needed.
    const sliderMax = computed(() => Math.max(Math.ceil(maxBudget.value), 1))
    // Step of 1 USD keeps the slider value identical to the Budget card and the max label
    // (no step rounding mismatch). The API always receives USD; labels convert for display.
    const sliderStep = 1

    const formatCurrency = (value) => formatCurrencyUtil(value, currentCurrency.value)
    const trendLabel = (trend) => {
      const key = `trends.${trend}`
      const label = t(key)
      return label === key ? trend : label
    }

    // Guards against out-of-order responses: only the latest request may update state
    let requestId = 0
    const fetchRecommendations = async () => {
      const id = ++requestId
      try {
        const data = await api.getRestockRecommendations(budget.value)
        if (id !== requestId) return
        items.value = data.items
        totalCost.value = data.total_cost
        remainingBudget.value = data.remaining_budget
        maxBudget.value = data.total_needed_cost
        error.value = null
        // The max can shrink (e.g. after placing an order). Clamp the budget to it and
        // re-fetch so slider, Budget card and table all describe the same plan.
        const newMax = Math.max(Math.ceil(data.total_needed_cost), 0)
        if (budget.value > newMax) {
          budget.value = newMax
          await fetchRecommendations()
        }
      } catch (err) {
        if (id !== requestId) return
        error.value = t('restocking.loadError', { message: err.message })
      }
    }

    // Debounce slider changes so dragging does not fire a request per tick
    let debounceTimer = null
    const onBudgetInput = () => {
      clearTimeout(debounceTimer)
      debounceTimer = setTimeout(fetchRecommendations, 250)
    }

    const loadInitial = async () => {
      try {
        // First call (budget 0) only discovers the slider maximum
        const data = await api.getRestockRecommendations(0)
        maxBudget.value = data.total_needed_cost
        // Default to roughly half of the maximum
        budget.value = Math.round(data.total_needed_cost / 2)
        await fetchRecommendations()
      } catch (err) {
        error.value = t('restocking.loadError', { message: err.message })
      } finally {
        loading.value = false
      }
    }

    const placeOrder = async () => {
      if (items.value.length === 0 || submitting.value) return
      submitting.value = true
      error.value = null
      confirmation.value = null
      try {
        confirmation.value = await api.createRestockOrder({
          budget: budget.value,
          items: items.value.map(i => ({ sku: i.sku, quantity: i.quantity }))
        })
        // Stock needs have changed; refresh the plan
        await fetchRecommendations()
      } catch (err) {
        error.value = t('restocking.orderError', { message: err.message })
      } finally {
        submitting.value = false
      }
    }

    onMounted(loadInitial)
    onBeforeUnmount(() => clearTimeout(debounceTimer))

    return {
      t,
      loading,
      submitting,
      error,
      confirmation,
      budget,
      sliderMax,
      sliderStep,
      items,
      totalCost,
      remainingBudget,
      formatCurrency,
      trendLabel,
      translateProductName,
      onBudgetInput,
      placeOrder
    }
  }
}
</script>

<style scoped>
.slider-card {
  padding: 1.25rem 1.5rem;
  margin-bottom: 1.5rem;
}

.slider-label {
  display: block;
  font-size: 0.875rem;
  font-weight: 600;
  color: var(--text);
  margin-bottom: 0.75rem;
}

.budget-slider {
  accent-color: var(--accent);
  width: 100%;
  height: 6px;
  border-radius: 3px;
  background: var(--border);
  appearance: none;
  -webkit-appearance: none;
  outline: none;
  cursor: pointer;
}

.budget-slider::-webkit-slider-thumb {
  -webkit-appearance: none;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: var(--accent);
  border: 2px solid var(--surface);
  box-shadow: var(--shadow);
}

.budget-slider::-moz-range-thumb {
  width: 18px;
  height: 18px;
  border-radius: 50%;
  background: var(--accent);
  border: 2px solid var(--surface);
  box-shadow: var(--shadow);
}

.budget-slider:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 4px;
}

.slider-scale {
  display: flex;
  justify-content: space-between;
  margin-top: 0.5rem;
  font-size: 0.813rem;
  color: var(--text-muted);
}

.place-order-btn {
  background: var(--accent);
  color: var(--on-accent);
  border: none;
  border-radius: 6px;
  padding: 0.5rem 1.25rem;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.2s;
}

.place-order-btn:hover:not(:disabled) {
  background: var(--accent-hover);
}

.place-order-btn:disabled {
  background: var(--border);
  color: var(--text-muted);
  cursor: not-allowed;
}

.confirmation {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
  padding: 0.875rem 1.25rem;
  margin-bottom: 1.5rem;
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-left: 4px solid var(--accent);
  border-radius: 8px;
  color: var(--text);
  font-size: 0.875rem;
}

.confirmation-link {
  color: var(--text);
  font-weight: 600;
  text-decoration: underline;
}

.empty-state {
  padding: 2rem;
  text-align: center;
  color: var(--text-muted);
}
</style>
