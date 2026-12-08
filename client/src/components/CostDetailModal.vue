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
            <h3 :id="titleId" class="modal-title">{{ t('modals.cost.title', { month: monthLabel }) }}</h3>
            <button class="close-button" type="button" :aria-label="t('common.close')" @click="close">
              <svg width="20" height="20" viewBox="0 0 20 20" fill="none" aria-hidden="true">
                <path d="M15 5L5 15M5 5L15 15" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
              </svg>
            </button>
          </div>

          <div class="modal-body">
            <div class="cost-summary">
              <div class="summary-card total">
                <div class="summary-label">{{ t('modals.cost.totalCosts') }}</div>
                <div class="summary-value">{{ money(totalCosts) }}</div>
              </div>
            </div>

            <div class="cost-breakdown">
              <div class="cost-item procurement">
                <div class="cost-header">
                  <div class="cost-icon">
                    <svg aria-hidden="true" width="24" height="24" viewBox="0 0 24 24" fill="none">
                      <rect x="4" y="6" width="16" height="14" rx="2" stroke="currentColor" stroke-width="2"/>
                      <path d="M8 6V4M16 6V4M4 10H20" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
                    </svg>
                  </div>
                  <div class="cost-info">
                    <div class="cost-name">{{ t('modals.cost.procurement') }}</div>
                    <div class="cost-amount">{{ money(costData.procurement) }}</div>
                  </div>
                </div>
                <div class="cost-percentage">{{ t('modals.cost.ofTotal', { percent: percentage(costData.procurement) }) }}</div>
              </div>

              <div class="cost-item operational">
                <div class="cost-header">
                  <div class="cost-icon">
                    <svg aria-hidden="true" width="24" height="24" viewBox="0 0 24 24" fill="none">
                      <circle cx="12" cy="12" r="8" stroke="currentColor" stroke-width="2"/>
                      <path d="M12 8V12L15 15" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
                    </svg>
                  </div>
                  <div class="cost-info">
                    <div class="cost-name">{{ t('modals.cost.operational') }}</div>
                    <div class="cost-amount">{{ money(costData.operational) }}</div>
                  </div>
                </div>
                <div class="cost-percentage">{{ t('modals.cost.ofTotal', { percent: percentage(costData.operational) }) }}</div>
              </div>

              <div class="cost-item labor">
                <div class="cost-header">
                  <div class="cost-icon">
                    <svg aria-hidden="true" width="24" height="24" viewBox="0 0 24 24" fill="none">
                      <circle cx="12" cy="8" r="4" stroke="currentColor" stroke-width="2"/>
                      <path d="M6 20C6 16.6863 8.68629 14 12 14C15.3137 14 18 16.6863 18 20" stroke="currentColor" stroke-width="2"/>
                    </svg>
                  </div>
                  <div class="cost-info">
                    <div class="cost-name">{{ t('modals.cost.labor') }}</div>
                    <div class="cost-amount">{{ money(costData.labor) }}</div>
                  </div>
                </div>
                <div class="cost-percentage">{{ t('modals.cost.ofTotal', { percent: percentage(costData.labor) }) }}</div>
              </div>

              <div class="cost-item overhead">
                <div class="cost-header">
                  <div class="cost-icon">
                    <svg aria-hidden="true" width="24" height="24" viewBox="0 0 24 24" fill="none">
                      <path d="M3 12L5 10M5 10L12 3L19 10M5 10V20C5 20.5523 5.44772 21 6 21H9M19 10L21 12M19 10V20C19 20.5523 18.5523 21 18 21H15M9 21C9 21 9 18 9 16C9 14 10 14 12 14C14 14 15 14 15 16C15 18 15 21 15 21M9 21H15" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
                    </svg>
                  </div>
                  <div class="cost-info">
                    <div class="cost-name">{{ t('modals.cost.overhead') }}</div>
                    <div class="cost-amount">{{ money(costData.overhead) }}</div>
                  </div>
                </div>
                <div class="cost-percentage">{{ t('modals.cost.ofTotal', { percent: percentage(costData.overhead) }) }}</div>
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
import { useModal } from '../composables/useModal'
import { formatCurrency } from '../utils/currency'

const { t, currentCurrency } = useI18n()

const props = defineProps({
  isOpen: {
    type: Boolean,
    default: false
  },
  costData: {
    type: Object,
    default: null
  }
})

const emit = defineEmits(['close'])

const visible = computed(() => props.isOpen && !!props.costData)

const close = () => {
  emit('close')
}

const { dialogRef, titleId, overlayHandlers } = useModal(() => visible.value, close)

// Source amounts are USD; formatCurrency converts to JPY when needed
const money = (value) => formatCurrency(Number(value) || 0, currentCurrency.value)

// Translate the backend month abbreviation ('Jan') via months.* when a key exists
const monthLabel = computed(() => {
  const month = props.costData?.month || ''
  const key = `months.${month.toLowerCase()}`
  const label = t(key)
  return label === key ? month : label
})

const totalCosts = computed(() => {
  if (!props.costData) return 0
  const c = props.costData
  return (Number(c.procurement) || 0) + (Number(c.operational) || 0) +
         (Number(c.labor) || 0) + (Number(c.overhead) || 0)
})

// Share of total as a 1-decimal string; 0 when there is no total (avoid divide by zero)
const percentage = (value) => {
  if (totalCosts.value === 0) return '0.0'
  return (((Number(value) || 0) / totalCosts.value) * 100).toFixed(1)
}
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
  max-width: 600px;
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

.cost-summary {
  margin-bottom: 2rem;
}

.summary-card {
  padding: 1.5rem;
  border-radius: 10px;
  text-align: center;
}

.summary-card.total {
  background: linear-gradient(135deg, var(--accent) 0%, var(--accent-hover) 100%);
  color: var(--on-accent);
}

.summary-label {
  font-size: 0.875rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  opacity: 0.9;
  margin-bottom: 0.5rem;
}

.summary-value {
  font-size: 2.25rem;
  font-weight: 700;
}

.cost-breakdown {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.cost-item {
  padding: 1.25rem;
  border-radius: 10px;
  border: 2px solid;
}

.cost-item.procurement {
  border-color: var(--info);
  background: var(--info-soft);
}

.cost-item.operational {
  border-color: var(--accent);
  background: var(--accent-soft);
}

.cost-item.labor {
  border-color: var(--success);
  background: var(--success-soft);
}

.cost-item.overhead {
  border-color: var(--warning);
  background: var(--warning-soft);
}

.cost-header {
  display: flex;
  align-items: center;
  gap: 1rem;
  margin-bottom: 0.5rem;
}

.cost-icon {
  width: 48px;
  height: 48px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.cost-item.procurement .cost-icon {
  background: var(--accent);
  color: var(--on-accent);
}

.cost-item.operational .cost-icon {
  background: var(--accent);
  color: var(--on-accent);
}

.cost-item.labor .cost-icon {
  background: var(--success);
  color: var(--on-accent);
}

.cost-item.overhead .cost-icon {
  background: var(--warning);
  color: var(--on-accent);
}

.cost-info {
  flex: 1;
}

.cost-name {
  font-weight: 600;
  color: var(--text);
  font-size: 1rem;
  margin-bottom: 0.25rem;
}

.cost-amount {
  font-size: 1.5rem;
  font-weight: 700;
  color: var(--text);
}

.cost-percentage {
  font-size: 0.875rem;
  color: var(--text-muted);
  font-weight: 500;
}

.modal-footer {
  padding: 1.5rem;
  border-top: 1px solid var(--border);
  display: flex;
  justify-content: flex-end;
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
