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
            <h3 :id="titleId" class="modal-title">{{ t('modals.product.title') }}</h3>
            <button class="close-button" type="button" :aria-label="t('common.close')" @click="close">
              <svg width="20" height="20" viewBox="0 0 20 20" fill="none" aria-hidden="true">
                <path d="M15 5L5 15M5 5L15 15" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
              </svg>
            </button>
          </div>

          <div class="modal-body">
            <div class="product-header">
              <div class="product-icon">
                <svg width="48" height="48" viewBox="0 0 48 48" fill="none" aria-hidden="true">
                  <rect x="8" y="12" width="32" height="28" rx="2" stroke="currentColor" stroke-width="2.5"/>
                  <path d="M16 8V16M32 8V16M8 20H40" stroke="currentColor" stroke-width="2.5" stroke-linecap="round"/>
                </svg>
              </div>
              <div class="product-title-section">
                <h4 class="product-name">{{ translateProductName(product.name) }}</h4>
                <div class="product-sku">{{ t('modals.sku') }}: {{ product.sku }}</div>
              </div>
              <span class="stock-badge" :class="stockBadgeClass">
                {{ stockLabel }}
              </span>
            </div>

            <div class="info-grid">
              <div class="info-item">
                <div class="info-label">{{ t('modals.product.category') }}</div>
                <div class="info-value">{{ categoryLabel }}</div>
              </div>

              <div class="info-item">
                <div class="info-label">{{ t('modals.product.warehouse') }}</div>
                <div class="info-value">{{ warehouseLabel }}</div>
              </div>

              <div class="info-item">
                <div class="info-label">{{ t('modals.product.unitsOrdered') }}</div>
                <div class="info-value">{{ product.unitsOrdered }}</div>
              </div>

              <div class="info-item">
                <div class="info-label">{{ t('modals.product.totalRevenue') }}</div>
                <div class="info-value">{{ formatCurrency(Number(product.revenue) || 0, currentCurrency) }}</div>
              </div>

              <div class="info-item">
                <div class="info-label">{{ t('modals.product.currentStock') }}</div>
                <div class="info-value">{{ unitsText(quantityOnHand) }}</div>
              </div>

              <div class="info-item">
                <div class="info-label">{{ t('modals.product.reorderPoint') }}</div>
                <div class="info-value">{{ unitsText(reorderPoint) }}</div>
              </div>

              <div class="info-item">
                <div class="info-label">{{ t('modals.product.firstOrderDate') }}</div>
                <div class="info-value">{{ formatDate(product.firstOrderDate) }}</div>
              </div>

              <div class="info-item">
                <div class="info-label">{{ t('modals.product.stockStatus') }}</div>
                <div class="info-value">
                  <span :class="['badge', stockBadgeClass]">
                    {{ stockLabel }}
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
import { computed, ref, watch } from 'vue'
import { useI18n } from '../composables/useI18n'
import { useModal, formatModalDate, translateCategoryName } from '../composables/useModal'
import { formatCurrency } from '../utils/currency'
import { api } from '../api'

const { t, currentLocale, currentCurrency, translateProductName, translateWarehouse } = useI18n()

const props = defineProps({
  isOpen: {
    type: Boolean,
    default: false
  },
  product: {
    type: Object,
    default: null
  }
})

const emit = defineEmits(['close'])

const visible = computed(() => props.isOpen && !!props.product)

const close = () => {
  emit('close')
}

const { dialogRef, titleId, overlayHandlers } = useModal(() => visible.value, close)

// The product object built by the Dashboard has no stock fields, so look them up
// from the inventory API by SKU when they are missing.
const inventoryRecord = ref(null)

const pickNumber = (...values) => {
  for (const v of values) {
    if (v !== undefined && v !== null && v !== '' && !isNaN(Number(v))) return Number(v)
  }
  return null
}

const quantityOnHand = computed(() => pickNumber(
  props.product?.quantityOnHand,
  props.product?.quantity_on_hand,
  inventoryRecord.value?.quantity_on_hand
))

const reorderPoint = computed(() => pickNumber(
  props.product?.reorderPoint,
  props.product?.reorder_point,
  inventoryRecord.value?.reorder_point
))

watch(
  () => [visible.value, props.product?.sku],
  async ([isVisible, sku]) => {
    inventoryRecord.value = null
    if (!isVisible || !sku) return
    if (quantityOnHand.value !== null && reorderPoint.value !== null) return
    try {
      const items = await api.getInventory({})
      // Ignore a stale response if the modal moved on to another product
      if (props.product?.sku === sku) {
        inventoryRecord.value = items.find(i => i.sku === sku) || null
      }
    } catch (err) {
      console.error('Failed to load inventory for product', err)
    }
  },
  { immediate: true }
)

const unitsText = (value) => value === null ? t('modals.na') : t('modals.units', { count: value })

const categoryLabel = computed(() => {
  const c = props.product?.category
  if (!c || c === 'Unknown') return t('modals.unknown')
  return translateCategoryName(c, t)
})

const warehouseLabel = computed(() => {
  const w = props.product?.warehouse
  if (!w || w === 'Unknown') return t('modals.unknown')
  return translateWarehouse(w)
})

const stockBadgeClass = computed(() => {
  const level = props.product?.stockLevel
  if (level === 'In Stock') return 'success'
  if (level === 'Low Stock') return 'warning'
  if (level === 'Out of Stock') return 'danger'
  return 'info'
})

const stockLabel = computed(() => {
  const level = props.product?.stockLevel
  if (level === 'In Stock') return t('status.inStock')
  if (level === 'Low Stock') return t('status.lowStock')
  if (level === 'Out of Stock') return t('modals.outOfStock')
  return level && level !== 'Unknown' ? level : t('modals.unknown')
})

const formatDate = (dateString) => formatModalDate(dateString, currentLocale.value, t('modals.na'))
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

.product-header {
  display: flex;
  align-items: center;
  gap: 1.25rem;
  padding-bottom: 1.5rem;
  border-bottom: 1px solid var(--border);
  margin-bottom: 2rem;
}

.product-icon {
  width: 64px;
  height: 64px;
  background: linear-gradient(135deg, var(--accent) 0%, var(--accent-hover) 100%);
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--on-accent);
  flex-shrink: 0;
}

.product-title-section {
  flex: 1;
  min-width: 0;
}

.product-name {
  font-size: 1.5rem;
  font-weight: 700;
  color: var(--text);
  margin: 0 0 0.5rem 0;
}

.product-sku {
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
