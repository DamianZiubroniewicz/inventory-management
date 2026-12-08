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
            <h3 :id="titleId" class="modal-title">
              {{ mode === 'view' ? t('purchaseOrder.viewTitle') : t('purchaseOrder.createTitle') }}
            </h3>
            <button class="close-button" type="button" @click="close" :aria-label="t('common.close')">
              <svg width="20" height="20" viewBox="0 0 20 20" fill="none" aria-hidden="true">
                <path d="M15 5L5 15M5 5L15 15" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
              </svg>
            </button>
          </div>

          <div class="modal-body">
            <div class="item-summary">
              <div>
                <div class="item-name">{{ translateProductName(backlogItem.item_name) }}</div>
                <div class="item-sku">{{ t('modals.sku') }}: {{ backlogItem.item_sku }}</div>
              </div>
              <span class="priority-badge" :class="backlogItem.priority">
                {{ priorityLabel }}
              </span>
            </div>

            <!-- View mode -->
            <template v-if="mode === 'view'">
              <div v-if="loading" class="state-msg">{{ t('common.loading') }}</div>
              <div v-else-if="loadError" class="error-msg">{{ loadError }}</div>
              <div v-else-if="order" class="info-grid">
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrder.supplier') }}</div>
                  <div class="info-value">{{ order.supplier_name }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrder.status') }}</div>
                  <div class="info-value">{{ statusLabel(order.status) }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrder.quantity') }}</div>
                  <div class="info-value">{{ order.quantity }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrder.unitCost') }}</div>
                  <div class="info-value">{{ money(order.unit_cost) }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrder.total') }}</div>
                  <div class="info-value">{{ money(order.quantity * order.unit_cost) }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrder.expectedDelivery') }}</div>
                  <div class="info-value">{{ formatDate(order.expected_delivery_date) }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrder.created') }}</div>
                  <div class="info-value">{{ formatDate(order.created_date) }}</div>
                </div>
                <div v-if="order.notes" class="info-item full">
                  <div class="info-label">{{ t('modals.po.notes') }}</div>
                  <div class="info-value">{{ order.notes }}</div>
                </div>
              </div>
            </template>

            <!-- Create mode -->
            <form v-else id="po-form" class="po-form" @submit.prevent="submit" novalidate>
              <div class="form-group">
                <label for="po-supplier">{{ t('purchaseOrder.supplier') }}</label>
                <input id="po-supplier" v-model.trim="form.supplier_name" type="text" data-autofocus />
                <div v-if="errors.supplier_name" class="field-error">{{ errors.supplier_name }}</div>
              </div>
              <div class="form-row">
                <div class="form-group">
                  <label for="po-qty">{{ t('purchaseOrder.quantity') }}</label>
                  <input id="po-qty" v-model.number="form.quantity" type="number" min="1" step="1" />
                  <div v-if="errors.quantity" class="field-error">{{ errors.quantity }}</div>
                </div>
                <div class="form-group">
                  <label for="po-cost">{{ t('purchaseOrder.unitCost') }}</label>
                  <input id="po-cost" v-model.number="form.unit_cost" type="number" min="0.01" step="0.01" />
                  <div v-if="isJpy" class="field-hint">
                    {{ t('modals.po.usdHint', { converted: unitCostDisplay }) }}
                  </div>
                  <div v-if="errors.unit_cost" class="field-error">{{ errors.unit_cost }}</div>
                </div>
              </div>
              <div class="form-group">
                <label for="po-date">{{ t('purchaseOrder.expectedDelivery') }}</label>
                <input id="po-date" v-model="form.expected_delivery_date" type="date" />
                <div v-if="errors.expected_delivery_date" class="field-error">{{ errors.expected_delivery_date }}</div>
              </div>
              <div class="form-group">
                <label for="po-notes">{{ t('modals.po.notesOptional') }}</label>
                <textarea id="po-notes" v-model="form.notes" rows="3"></textarea>
              </div>
              <div class="total-row">
                <span>{{ t('purchaseOrder.total') }}</span>
                <strong>{{ total === null ? t('modals.na') : money(total) }}</strong>
              </div>
              <div v-if="submitError" class="error-msg" role="alert">{{ submitError }}</div>
              <div v-if="notice" class="success-msg" role="status">{{ notice }}</div>
            </form>
          </div>

          <div class="modal-footer">
            <button type="button" class="btn-secondary" @click="close">{{ t('common.close') }}</button>
            <button
              v-if="mode !== 'view'"
              type="submit"
              form="po-form"
              class="btn-primary"
              :disabled="submitting || !!notice"
            >
              {{ submitting ? t('purchaseOrder.sending') : t('purchaseOrder.submit') }}
            </button>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script>
import { ref, reactive, computed, watch, onBeforeUnmount } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { useModal, formatModalDate } from '../composables/useModal'
import { formatCurrencyWithDecimals } from '../utils/currency'

// Turn a FastAPI error body into a readable string.
// `detail` is a string for HTTPException, or a list of {loc, msg} for 422 validation errors.
const extractDetail = (err) => {
  const detail = err?.response?.data?.detail
  if (typeof detail === 'string' && detail) return detail
  if (Array.isArray(detail) && detail.length) {
    return detail
      .map(d => {
        const field = Array.isArray(d.loc) ? d.loc[d.loc.length - 1] : ''
        return field && field !== 'body' ? `${field}: ${d.msg}` : d.msg
      })
      .filter(Boolean)
      .join('; ')
  }
  return ''
}

export default {
  name: 'PurchaseOrderModal',
  props: {
    isOpen: { type: Boolean, default: false },
    backlogItem: { type: Object, default: null },
    mode: { type: String, default: 'create' } // 'create' | 'view'
  },
  // 'conflict' is bound by the parent; declared so the Teleport fragment root
  // does not receive it as a fallthrough attribute
  emits: ['close', 'po-created', 'conflict'],
  setup(props, { emit }) {
    const { t, currentLocale, currentCurrency, translateProductName } = useI18n()

    const form = reactive({
      supplier_name: '',
      quantity: 1,
      unit_cost: 0,
      expected_delivery_date: '',
      notes: ''
    })
    const errors = reactive({})
    const submitting = ref(false)
    const submitError = ref('')
    const notice = ref('')
    const order = ref(null)
    const loading = ref(false)
    const loadError = ref('')

    // PO to hand to the parent once the confirmation message has been shown
    let pendingPo = null
    let noticeTimer = null

    const visible = computed(() => props.isOpen && !!props.backlogItem)
    const isJpy = computed(() => currentCurrency.value === 'JPY')

    // Amounts typed by the user and sent to the API are USD base values;
    // money() renders them in the active display currency.
    const money = (amount) => formatCurrencyWithDecimals(Number(amount) || 0, currentCurrency.value, 2)

    const quantityValid = computed(() => Number.isInteger(form.quantity) && form.quantity >= 1)
    // v-model.number yields '' for an empty field, so require a real finite number > 0
    const costValid = computed(() => typeof form.unit_cost === 'number' && isFinite(form.unit_cost) && form.unit_cost > 0)

    // null when either input is invalid so a bogus value (e.g. negative) is never displayed
    const total = computed(() => (quantityValid.value && costValid.value ? form.quantity * form.unit_cost : null))

    const unitCostDisplay = computed(() => money(costValid.value ? form.unit_cost : 0))

    const priorityLabel = computed(() => {
      const p = String(props.backlogItem?.priority || '').toLowerCase()
      const key = `priority.${p}`
      const label = t(key)
      return label === key ? (props.backlogItem?.priority || '') : label
    })

    const statusLabel = (status) => {
      if (!status) return t('modals.na')
      const key = `modals.po.status.${String(status).toLowerCase()}`
      const label = t(key)
      return label === key ? status : label
    }

    const clearNoticeTimer = () => {
      if (noticeTimer) clearTimeout(noticeTimer)
      noticeTimer = null
    }

    // Hand a created/existing PO to the parent exactly once, then close
    const flushPending = () => {
      clearNoticeTimer()
      if (pendingPo) {
        const po = pendingPo
        pendingPo = null
        emit('po-created', po)
      }
    }

    const resetForm = () => {
      const item = props.backlogItem
      const shortage = item ? item.quantity_needed - item.quantity_available : 1
      form.supplier_name = ''
      form.quantity = Math.max(1, shortage)
      form.unit_cost = 0
      form.expected_delivery_date = ''
      form.notes = ''
      Object.keys(errors).forEach(k => delete errors[k])
      submitError.value = ''
      notice.value = ''
      pendingPo = null
      clearNoticeTimer()
      submitting.value = false
    }

    const loadOrder = async () => {
      order.value = null
      loadError.value = ''
      loading.value = true
      try {
        order.value = await api.getPurchaseOrderByBacklogItem(props.backlogItem.id)
      } catch (err) {
        loadError.value = extractDetail(err) || t('purchaseOrder.loadError')
      } finally {
        loading.value = false
      }
    }

    // Re-initialise whenever the modal opens, or is reused for another item/mode,
    // so stale input or a previous item's PO is never shown.
    watch(
      () => [props.isOpen, props.backlogItem?.id, props.mode],
      () => {
        if (!props.isOpen || !props.backlogItem) return
        if (props.mode === 'view') loadOrder()
        else resetForm()
      },
      { immediate: true }
    )

    const validate = () => {
      Object.keys(errors).forEach(k => delete errors[k])
      if (!form.supplier_name) errors.supplier_name = t('purchaseOrder.required')
      if (!quantityValid.value) errors.quantity = t('modals.po.invalidQuantity')
      if (!costValid.value) errors.unit_cost = t('modals.po.invalidCost')
      if (!form.expected_delivery_date) errors.expected_delivery_date = t('purchaseOrder.required')
      return Object.keys(errors).length === 0
    }

    // Show a message, then notify the parent after a short delay (the parent closes the modal)
    const finishWithNotice = (message, po, delay) => {
      notice.value = message
      pendingPo = po
      clearNoticeTimer()
      noticeTimer = setTimeout(() => {
        flushPending()
        emit('close')
      }, delay)
    }

    const submit = async () => {
      if (submitting.value || notice.value || !validate()) return
      submitting.value = true
      submitError.value = ''
      try {
        const po = await api.createPurchaseOrder({
          backlog_item_id: props.backlogItem.id,
          supplier_name: form.supplier_name,
          quantity: form.quantity,
          unit_cost: form.unit_cost, // USD base value
          expected_delivery_date: form.expected_delivery_date,
          notes: form.notes || null
        })
        finishWithNotice(t('modals.po.created'), po, 1000)
      } catch (err) {
        const status = err.response?.status
        const detail = extractDetail(err)
        if (status === 409) {
          // A PO already exists: fetch it so the parent can flip its row to "View PO"
          try {
            const existing = await api.getPurchaseOrderByBacklogItem(props.backlogItem.id)
            finishWithNotice(detail || t('modals.po.alreadyExists'), existing, 1500)
          } catch (_) {
            submitError.value = detail || t('purchaseOrder.createError')
          }
        } else {
          submitError.value = detail || t('purchaseOrder.createError')
        }
      } finally {
        submitting.value = false
      }
    }

    const close = () => {
      // If closed during the confirmation delay, still tell the parent about the PO
      flushPending()
      emit('close')
    }

    const { dialogRef, titleId, overlayHandlers } = useModal(() => visible.value, close)

    onBeforeUnmount(clearNoticeTimer)

    const formatDate = (value) => formatModalDate(value, currentLocale.value, t('modals.na'))

    return {
      t, translateProductName, form, errors, submitting, submitError, notice,
      order, loading, loadError, total, submit, close, money, formatDate,
      visible, isJpy, unitCostDisplay, priorityLabel, statusLabel, dialogRef, titleId, overlayHandlers
    }
  }
}
</script>

<style scoped>
.modal-overlay {
  position: fixed;
  inset: 0;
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
  padding: 1.5rem;
}

.item-summary {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
  padding-bottom: 1rem;
  margin-bottom: 1.25rem;
  border-bottom: 1px solid var(--border);
}

.item-name {
  font-size: 1.125rem;
  font-weight: 700;
  color: var(--text);
}

.item-sku {
  font-size: 0.875rem;
  color: var(--text-muted);
  font-family: 'Monaco', 'Courier New', monospace;
}

.priority-badge {
  padding: 0.375rem 0.75rem;
  border-radius: 6px;
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.025em;
  flex-shrink: 0;
}

.priority-badge.high { background: var(--danger-soft); color: var(--danger); }
.priority-badge.medium { background: var(--warning-soft); color: var(--warning); }
.priority-badge.low { background: var(--info-soft); color: var(--info); }

.po-form {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.form-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1rem;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 0.375rem;
}

.form-group label {
  font-size: 0.813rem;
  font-weight: 600;
  color: var(--text-muted);
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.form-group input,
.form-group textarea {
  background: var(--surface-2);
  color-scheme: dark;
  padding: 0.625rem 0.75rem;
  border: 1px solid var(--border);
  border-radius: 8px;
  font-size: 0.938rem;
  font-family: inherit;
  color: var(--text);
}

.form-group input:focus,
.form-group textarea:focus {
  outline: none;
  border-color: var(--accent);
}

.field-error,
.error-msg {
  font-size: 0.813rem;
  color: var(--danger);
}

.error-msg {
  padding: 0.75rem;
  background: var(--danger-soft);
  border: 1px solid var(--danger);
  border-radius: 8px;
}

.success-msg {
  font-size: 0.875rem;
  color: var(--success);
  padding: 0.75rem;
  background: var(--success-soft);
  border: 1px solid var(--success);
  border-radius: 8px;
}

.field-hint {
  font-size: 0.75rem;
  color: var(--text-muted);
}

.state-msg {
  color: var(--text-muted);
  text-align: center;
  padding: 1.5rem 0;
}

.total-row {
  display: flex;
  justify-content: space-between;
  padding-top: 0.75rem;
  border-top: 1px solid var(--border);
  color: var(--text-muted);
}

.total-row strong {
  color: var(--text);
  font-size: 1.125rem;
}

.info-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 1.25rem;
}

.info-item {
  display: flex;
  flex-direction: column;
  gap: 0.375rem;
}

.info-item.full {
  grid-column: 1 / -1;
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
  word-break: break-word;
}

.modal-footer {
  padding: 1.25rem 1.5rem;
  border-top: 1px solid var(--border);
  display: flex;
  justify-content: flex-end;
  gap: 0.75rem;
}

.btn-secondary,
.btn-primary {
  padding: 0.625rem 1.25rem;
  border-radius: 8px;
  font-weight: 500;
  font-size: 0.875rem;
  cursor: pointer;
  transition: all 0.15s ease;
  font-family: inherit;
}

.btn-secondary {
  background: var(--surface-2);
  border: 1px solid var(--border);
  color: var(--text);
}

.btn-secondary:hover {
  background: var(--border);
}

.btn-primary {
  background: var(--accent);
  border: 1px solid var(--accent);
  color: var(--on-accent);
}

.btn-primary:hover:not(:disabled) {
  background: var(--accent-hover);
}

.btn-primary:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.modal-container:focus {
  outline: none;
}

.modal-enter-active,
.modal-leave-active {
  transition: opacity 0.2s ease;
}

.modal-enter-from,
.modal-leave-to {
  opacity: 0;
}
</style>
