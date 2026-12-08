import { ref, watch, nextTick, onBeforeUnmount } from 'vue'

const FOCUSABLE = 'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'

let idCounter = 0

/**
 * Shared dialog accessibility behaviour:
 * Escape closes, focus moves into the dialog on open and is restored on close,
 * Tab is trapped inside the dialog.
 *
 * @param {() => boolean} isVisible getter: true while the dialog is rendered
 * @param {() => void} onClose called when Escape is pressed
 */
export function useModal(isVisible, onClose) {
  const dialogRef = ref(null)
  const titleId = `modal-title-${++idCounter}`
  let previouslyFocused = null

  const onKeydown = (e) => {
    if (e.key === 'Escape') {
      e.preventDefault()
      onClose()
      return
    }
    if (e.key === 'Tab' && dialogRef.value) {
      const items = [...dialogRef.value.querySelectorAll(FOCUSABLE)]
      if (items.length === 0) {
        e.preventDefault()
        dialogRef.value.focus()
        return
      }
      const first = items[0]
      const last = items[items.length - 1]
      const active = document.activeElement
      if (e.shiftKey && (active === first || active === dialogRef.value)) {
        e.preventDefault()
        last.focus()
      } else if (!e.shiftKey && active === last) {
        e.preventDefault()
        first.focus()
      }
    }
  }

  const restoreFocus = () => {
    document.removeEventListener('keydown', onKeydown)
    if (previouslyFocused && previouslyFocused.isConnected) {
      previouslyFocused.focus()
    } else {
      // The trigger was re-rendered/removed while the dialog was open (e.g. a
      // "Create PO" button that becomes "View PO"). Fall back to the main
      // content region so keyboard focus does not drop to <body>.
      const main = document.querySelector('main, [role="main"]')
      if (main) {
        if (!main.hasAttribute('tabindex')) main.setAttribute('tabindex', '-1')
        main.focus({ preventScroll: true })
      }
    }
    previouslyFocused = null
  }

  watch(isVisible, async (visible) => {
    if (visible) {
      previouslyFocused = document.activeElement
      document.addEventListener('keydown', onKeydown)
      // Wait for the v-if content to render before moving focus
      await nextTick()
      const el = dialogRef.value
      if (el) (el.querySelector('[data-autofocus]') || el).focus()
    } else if (previouslyFocused !== null) {
      restoreFocus()
    }
  }, { immediate: true })

  onBeforeUnmount(() => {
    if (previouslyFocused !== null) restoreFocus()
  })

  // Close on overlay click only if the press ALSO started on the overlay, so
  // drag-selecting text inside the dialog and releasing outside does not close it.
  let pressStartedOnOverlay = false
  const overlayHandlers = {
    onMousedown: (e) => { pressStartedOnOverlay = e.target === e.currentTarget },
    onClick: (e) => {
      const shouldClose = pressStartedOnOverlay && e.target === e.currentTarget
      pressStartedOnOverlay = false
      if (shouldClose) onClose()
    }
  }

  return { dialogRef, titleId, overlayHandlers }
}

/**
 * Locale-aware long date with invalid-date protection.
 * Returns the fallback for empty or unparseable values.
 */
export function formatModalDate(value, locale, fallback) {
  if (!value) return fallback
  const date = new Date(value)
  if (isNaN(date.getTime())) return fallback
  // Date-only strings (YYYY-MM-DD) parse as UTC midnight; format in UTC so
  // the day does not shift for users west of Greenwich.
  const dateOnly = typeof value === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(value)
  return date.toLocaleDateString(locale === 'ja' ? 'ja-JP' : 'en-US', {
    year: 'numeric',
    month: 'long',
    day: 'numeric',
    ...(dateOnly ? { timeZone: 'UTC' } : {})
  })
}

// Map backend English category names to locale keys
const CATEGORY_KEYS = {
  'Circuit Boards': 'categories.circuitBoards',
  'Sensors': 'categories.sensors',
  'Actuators': 'categories.actuators',
  'Controllers': 'categories.controllers',
  'Power Supplies': 'categories.powerSupplies'
}

export function translateCategoryName(category, t) {
  return CATEGORY_KEYS[category] ? t(CATEGORY_KEYS[category]) : category
}
