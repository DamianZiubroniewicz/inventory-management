<template>
  <div ref="rootRef" class="language-switcher">
    <button
      ref="buttonRef"
      type="button"
      class="language-button"
      aria-haspopup="true"
      :aria-expanded="isDropdownOpen ? 'true' : 'false'"
      :aria-label="`${t('shell.languageMenu')}: ${localeName}`"
      @click="toggleDropdown"
    >
      <svg
        width="20"
        height="20"
        viewBox="0 0 20 20"
        fill="none"
        class="globe-icon"
        aria-hidden="true"
      >
        <circle cx="10" cy="10" r="7.5" stroke="currentColor" stroke-width="1.5"/>
        <path d="M3 10H17" stroke="currentColor" stroke-width="1.5"/>
        <path d="M10 3C10 3 7.5 5.5 7.5 10C7.5 14.5 10 17 10 17" stroke="currentColor" stroke-width="1.5"/>
        <path d="M10 3C10 3 12.5 5.5 12.5 10C12.5 14.5 10 17 10 17" stroke="currentColor" stroke-width="1.5"/>
      </svg>
      <span class="language-label">{{ localeName }}</span>
      <svg
        class="chevron"
        :class="{ 'chevron-open': isDropdownOpen }"
        width="16"
        height="16"
        viewBox="0 0 16 16"
        fill="none"
      >
        <path d="M4 6L8 10L12 6" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
      </svg>
    </button>

    <div v-if="isDropdownOpen" class="dropdown-menu">
      <button
        v-for="locale in availableLocales"
        :key="locale"
        type="button"
        class="dropdown-item"
        :class="{ active: currentLocale === locale }"
        :aria-current="currentLocale === locale ? 'true' : undefined"
        :lang="locale"
        @click="selectLanguage(locale)"
      >
        <span class="language-name">{{ getLanguageName(locale) }}</span>
        <svg
          v-if="currentLocale === locale"
          width="18"
          height="18"
          viewBox="0 0 18 18"
          fill="none"
          class="check-icon"
        >
          <path d="M4 9L7.5 12.5L14 6" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
        </svg>
      </button>
    </div>
  </div>
</template>

<script setup>
import { ref, watch, onBeforeUnmount } from 'vue'
import { useI18n } from '../composables/useI18n'

const { t, currentLocale, setLocale, availableLocales, localeName } = useI18n()

const rootRef = ref(null)
const buttonRef = ref(null)

const isDropdownOpen = ref(false)

const languageNames = {
  en: 'English',
  ja: '日本語'
}

const getLanguageName = (locale) => {
  return languageNames[locale] || locale
}

const toggleDropdown = () => {
  isDropdownOpen.value = !isDropdownOpen.value
}

// Close on outside click / Escape. Listeners exist only while the menu is open
// and are always removed (no timers involved).
const onDocumentClick = (event) => {
  if (rootRef.value && !rootRef.value.contains(event.target)) {
    isDropdownOpen.value = false
  }
}

const onKeydown = (event) => {
  if (event.key === 'Escape') {
    isDropdownOpen.value = false
    buttonRef.value?.focus()
  }
}

const removeListeners = () => {
  document.removeEventListener('click', onDocumentClick)
  document.removeEventListener('keydown', onKeydown)
}

watch(isDropdownOpen, (open) => {
  removeListeners()
  if (open) {
    document.addEventListener('click', onDocumentClick)
    document.addEventListener('keydown', onKeydown)
  }
})

onBeforeUnmount(removeListeners)

const selectLanguage = (locale) => {
  setLocale(locale)
  isDropdownOpen.value = false
  buttonRef.value?.focus()
}
</script>

<style scoped>
.language-switcher {
  position: relative;
}

.language-button {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.5rem 0.625rem;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s ease;
  font-family: inherit;
  font-size: 0.875rem;
  color: var(--text);
  white-space: nowrap;
}

.language-button:hover {
  background: var(--surface-2);
  border-color: var(--text-muted);
}

.globe-icon {
  color: var(--text-muted);
  flex-shrink: 0;
}

.language-label {
  font-weight: 500;
}

.chevron {
  color: var(--text-muted);
  transition: transform 0.2s ease;
  flex-shrink: 0;
}

.chevron-open {
  transform: rotate(180deg);
}

.dropdown-menu {
  position: absolute;
  top: calc(100% + 0.5rem);
  right: 0;
  min-width: 160px;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 10px;
  box-shadow: var(--shadow);
  z-index: 1000;
  overflow: hidden;
}

.dropdown-item {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  padding: 0.75rem 1rem;
  background: none;
  border: none;
  text-align: left;
  cursor: pointer;
  transition: background 0.15s ease;
  font-family: inherit;
  font-size: 0.875rem;
  font-weight: 500;
  color: var(--text);
}

.dropdown-item:hover {
  background: var(--surface-2);
}

.dropdown-item.active {
  background: var(--info-soft);
  color: var(--accent);
}

.language-name {
  flex: 1;
}

.check-icon {
  color: var(--accent);
  flex-shrink: 0;
}

/* Save header width: show only the globe + chevron on narrow screens */
@media (max-width: 640px) {
  .language-label {
    display: none;
  }
}
</style>
