<template>
  <Teleport to="body">
    <Transition name="modal">
      <div v-if="visible" class="modal-overlay" @mousedown="overlayHandlers.onMousedown" @click="overlayHandlers.onClick">
        <div
          ref="dialogRef"
          class="modal-container"
          role="dialog"
          aria-modal="true"
          :aria-labelledby="titleId"
          tabindex="-1"
        >
          <div class="modal-header">
            <h3 :id="titleId" class="modal-title">{{ t('modals.inventory.title') }}</h3>
            <button class="close-button" type="button" :aria-label="t('common.close')" @click="close">
              <svg width="20" height="20" viewBox="0 0 20 20" fill="none" aria-hidden="true">
                <path d="M15 5L5 15M5 5L15 15" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
              </svg>
            </button>
          </div>

          <div class="modal-body">
            <div class="item-header">
              <div class="item-icon" :class="stockIconClass">
                <svg width="48" height="48" viewBox="0 0 48 48" fill="none" aria-hidden="true">
                  <rect x="8" y="12" width="32" height="28" rx="2" stroke="currentColor" stroke-width="2.5"/>
                  <path d="M16 8V16M32 8V16M8 20H40" stroke="currentColor" stroke-width="2.5" stroke-linecap="round"/>
                  <path d="M16 28H32M16 34H24" stroke="currentColor" stroke-width="2.5" stroke-linecap="round"/>
                </svg>
              </div>
              <div class="item-title-section">
                <h4 class="item-name">{{ translateProductName(inventoryItem.name) }}</h4>
                <div class="item-sku">{{ t('modals.sku') }}: {{ inventoryItem.sku }}</div>
              </div>
              <span class="stock-badge" :class="stockStatusClass">
                {{ stockStatusLabel }}
              </span>
            </div>

            <div class="stock-summary">
              <div class="summary-card primary">
                <div class="summary-label">{{ t('modals.inventory.quantityOnHand') }}</div>
                <div class="summary-value">{{ t('modals.units', { count: quantityOnHand }) }}</div>
              </div>
              <div class="summary-card" :class="summaryCardClass">
                <div class="summary-label">{{ t('modals.inventory.stockLevel') }}</div>
                <div class="summary-value">{{ stockPercentage }}%</div>
                <div class="summary-subtitle">{{ t('modals.inventory.vsReorder') }}</div>
              </div>
            </div>

            <div class="info-grid">
              <div class="info-item">
                <div class="info-label">{{ t('modals.inventory.category') }}</div>
                <div class="info-value">{{ translateCategoryName(inventoryItem.category, t) }}</div>
              </div>

              <div class="info-item" v-if="inventoryItem.location">
                <div class="info-label">{{ t('modals.inventory.location') }}</div>
                <div class="info-value">{{ translateWarehouse(inventoryItem.location) }}</div>
              </div>

              <div class="info-item">
                <div class="info-label">{{ t('modals.inventory.reorderPoint') }}</div>
                <div class="info-value">{{ t('modals.units', { count: reorderPoint }) }}</div>
              </div>

              <div class="info-item">
                <div class="info-label">
                  {{ unitsDiff >= 0 ? t('modals.inventory.unitsAbove') : t('modals.inventory.unitsBelow') }}
                </div>
                <div class="info-value">
                  <span :style="{ color: unitsDiff >= 0 ? 'var(--success)' : 'var(--danger)' }">
                    {{ t('modals.units', { count: Math.abs(unitsDiff) }) }}
                  </span>
                </div>
              </div>

              <div class="info-item">
                <div class="info-label">{{ t('modals.inventory.unitCost') }}</div>
                <div class="info-value">{{ formatCurrencyWithDecimals(unitCost, currentCurrency, 2) }}</div>
              </div>

              <div class="info-item">
                <div class="info-label">{{ t('modals.inventory.totalValue') }}</div>
                <div class="info-value total-value">
                  {{ formatCurrencyWithDecimals(totalValue, currentCurrency, 2) }}
                </div>
              </div>

              <!-- Warehouse is the city field; location above is the bin/aisle code -->
              <div class="info-item" v-if="inventoryItem.warehouse">
                <div class="info-label">{{ t('modals.inventory.warehouse') }}</div>
                <div class="info-value">{{ translateWarehouse(inventoryItem.warehouse) }}</div>
              </div>

              <div class="info-item">
                <div class="info-label">{{ t('modals.inventory.status') }}</div>
                <div class="info-value">
                  <span :class="['badge', stockStatusClass]">
                    {{ stockStatusLabel }}
                  </span>
                </div>
              </div>
            </div>
          </div>

          <div class="modal-footer">
            <button type="button" class="btn-secondary" @click="close">{{ t('common.close') }}</button>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup>
import { computed } from 'vue'
import { useI18n } from '../composables/useI18n'
import { useModal, translateCategoryName } from '../composables/useModal'
import { formatCurrencyWithDecimals } from '../utils/currency'

const { t, currentCurrency, translateProductName, translateWarehouse } = useI18n()

const props = defineProps({
  isOpen: {
    type: Boolean,
    default: false
  },
  inventoryItem: {
    type: Object,
    default: null
  }
})

const emit = defineEmits(['close'])

const visible = computed(() => props.isOpen && !!props.inventoryItem)

const close = () => {
  emit('close')
}

const { dialogRef, titleId, overlayHandlers } = useModal(() => visible.value, close)

// Coerced numeric fields so missing data never renders NaN
const quantityOnHand = computed(() => Math.max(0, Number(props.inventoryItem?.quantity_on_hand) || 0))
const reorderPoint = computed(() => Math.max(0, Number(props.inventoryItem?.reorder_point) || 0))
const unitCost = computed(() => Number(props.inventoryItem?.unit_cost) || 0)

const totalValue = computed(() => quantityOnHand.value * unitCost.value)

// Signed distance from the reorder point: positive = above, negative = below.
// The template shows the absolute value under an Above/Below label.
const unitsDiff = computed(() => quantityOnHand.value - reorderPoint.value)

// Stock on hand as a percentage of the reorder point (guarded against divide by zero)
const stockPercentage = computed(() => {
  if (reorderPoint.value === 0) return 0
  return Math.round((quantityOnHand.value / reorderPoint.value) * 100)
})

const stockStatus = computed(() => {
  if (!props.inventoryItem) return 'unknown'
  if (quantityOnHand.value <= reorderPoint.value) return 'lowStock'
  if (quantityOnHand.value <= reorderPoint.value * 1.5) return 'adequate'
  return 'inStock'
})

const stockStatusLabel = computed(() =>
  stockStatus.value === 'unknown' ? t('modals.unknown') : t(`status.${stockStatus.value}`)
)

const stockStatusClass = computed(() => {
  if (stockStatus.value === 'lowStock') return 'danger'
  if (stockStatus.value === 'adequate') return 'warning'
  return 'success'
})

const stockIconClass = computed(() => `${stockStatusClass.value}-icon`)
const summaryCardClass = computed(() => `${stockStatusClass.value}-card`)
</script>

<style scoped>
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: var(--overlay);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 2000;
  padding: 1rem;
}

.modal-container {
  background: var(--surface);
  border-radius: 12px;
  box-shadow: var(--shadow);
  max-width: 700px;
  width: 100%;
  max-height: 90vh;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.modal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 1.5rem;
  border-bottom: 1px solid var(--border);
}

.modal-title {
  font-size: 1.25rem;
  font-weight: 700;
  color: var(--text);
  letter-spacing: -0.025em;
}

.close-button {
  background: none;
  border: none;
  color: var(--text-muted);
  cursor: pointer;
  padding: 0.5rem;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 6px;
  transition: all 0.15s ease;
}

.close-button:hover {
  background: var(--surface-2);
  color: var(--text);
}

.modal-body {
  flex: 1;
  overflow-y: auto;
  padding: 2rem;
}

.item-header {
  display: flex;
  align-items: center;
  gap: 1.25rem;
  padding-bottom: 1.5rem;
  border-bottom: 1px solid var(--border);
  margin-bottom: 1.5rem;
}

.item-icon {
  width: 64px;
  height: 64px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--on-accent);
  flex-shrink: 0;
}

.item-icon.success-icon {
  background: linear-gradient(135deg, var(--success) 0%, var(--success) 100%);
}

.item-icon.warning-icon {
  background: linear-gradient(135deg, var(--warning) 0%, var(--warning) 100%);
}

.item-icon.danger-icon {
  background: linear-gradient(135deg, var(--danger) 0%, var(--danger) 100%);
}

.item-title-section {
  flex: 1;
  min-width: 0;
}

.item-name {
  font-size: 1.5rem;
  font-weight: 700;
  color: var(--text);
  margin: 0 0 0.5rem 0;
}

.item-sku {
  font-size: 0.875rem;
  color: var(--text-muted);
  font-family: 'Monaco', 'Courier New', monospace;
}

.stock-badge {
  padding: 0.5rem 1rem;
  border-radius: 6px;
  font-size: 0.875rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.025em;
  flex-shrink: 0;
}

.stock-badge.success {
  background: var(--success-soft);
  color: var(--success);
}

.stock-badge.warning {
  background: var(--warning-soft);
  color: var(--warning);
}

.stock-badge.danger {
  background: var(--danger-soft);
  color: var(--danger);
}

.stock-summary {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 1rem;
  margin-bottom: 2rem;
}

.summary-card {
  padding: 1.25rem;
  border-radius: 10px;
  border: 2px solid;
}

.summary-card.primary {
  border-color: var(--info);
  background: var(--info-soft);
}

.summary-card.success-card {
  border-color: var(--success);
  background: var(--success-soft);
}

.summary-card.warning-card {
  border-color: var(--warning);
  background: var(--warning-soft);
}

.summary-card.danger-card {
  border-color: var(--danger);
  background: var(--danger-soft);
}

.summary-label {
  font-size: 0.813rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--text-muted);
  margin-bottom: 0.5rem;
}

.summary-value {
  font-size: 1.875rem;
  font-weight: 700;
  color: var(--text);
}

.summary-subtitle {
  font-size: 0.75rem;
  color: var(--text-muted);
  margin-top: 0.25rem;
}

.info-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 1.5rem;
}

.info-item {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.info-label {
  font-size: 0.813rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--text-muted);
}

.info-value {
  font-size: 0.938rem;
  color: var(--text);
  font-weight: 500;
}

.info-value.total-value {
  font-size: 1.125rem;
  color: var(--accent);
  font-weight: 700;
}

.modal-footer {
  padding: 1.5rem;
  border-top: 1px solid var(--border);
  display: flex;
  justify-content: flex-end;
  gap: 0.75rem;
}

.btn-secondary {
  padding: 0.625rem 1.25rem;
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: 8px;
  font-weight: 500;
  font-size: 0.875rem;
  color: var(--text);
  cursor: pointer;
  transition: all 0.15s ease;
  font-family: inherit;
}

.btn-secondary:hover {
  background: var(--border);
  border-color: var(--text-muted);
}

.modal-container:focus {
  outline: none;
}

/* Modal transition animations */
.modal-enter-active,
.modal-leave-active {
  transition: opacity 0.2s ease;
}

.modal-enter-from,
.modal-leave-to {
  opacity: 0;
}

.modal-enter-active .modal-container,
.modal-leave-active .modal-container {
  transition: transform 0.2s ease;
}

.modal-enter-from .modal-container,
.modal-leave-to .modal-container {
  transform: scale(0.95);
}
</style>
