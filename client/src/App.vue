<template>
  <div class="app">
    <header class="top-nav" ref="headerRef">
      <div class="nav-container">
        <div class="logo">
          <h1>{{ t('nav.companyName') }}</h1>
          <span class="subtitle">{{ t('nav.subtitle') }}</span>
        </div>
        <!-- Below the collapse breakpoint the nav becomes a dropdown panel toggled by menuOpen -->
        <nav
          id="main-nav"
          class="nav-tabs"
          :class="{ open: menuOpen }"
          :aria-label="t('shell.mainNavigation')"
        >
          <router-link
            v-for="item in navItems"
            :key="item.to"
            :to="item.to"
            :class="{ active: $route.path === item.to }"
          >
            {{ t(item.label) }}
          </router-link>
        </nav>
        <div class="nav-actions">
          <LanguageSwitcher />
          <ProfileMenu
            @show-profile-details="showProfileDetails = true"
            @show-tasks="showTasks = true"
          />
          <button
            ref="menuButtonRef"
            type="button"
            class="menu-toggle"
            aria-controls="main-nav"
            :aria-expanded="menuOpen ? 'true' : 'false'"
            :aria-label="menuOpen ? t('shell.closeMenu') : t('shell.openMenu')"
            @click="menuOpen = !menuOpen"
          >
            <svg width="20" height="20" viewBox="0 0 20 20" fill="none" aria-hidden="true">
              <path v-if="!menuOpen" d="M3 5H17M3 10H17M3 15H17" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
              <path v-else d="M5 5L15 15M15 5L5 15" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
            </svg>
          </button>
        </div>
      </div>
    </header>
    <FilterBar />
    <main class="main-content">
      <router-view />
    </main>

    <ProfileDetailsModal
      :is-open="showProfileDetails"
      @close="showProfileDetails = false"
    />

    <TasksModal
      :is-open="showTasks"
      :tasks="tasks"
      :open-count="openTaskCount"
      @close="showTasks = false"
      @add-task="addTask"
      @delete-task="deleteTask"
      @toggle-task="toggleTask"
    />

    <!-- Non-blocking notice (e.g. logout in this demo) -->
    <div v-if="notice" class="toast" role="status">
      <span>{{ notice }}</span>
      <button type="button" class="toast-close" :aria-label="t('shell.dismiss')" @click="dismissNotice">
        <svg width="14" height="14" viewBox="0 0 20 20" fill="none" aria-hidden="true">
          <path d="M15 5L5 15M5 5L15 15" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
        </svg>
      </button>
    </div>
  </div>
</template>

<script>
import { ref, watch, onMounted, onBeforeUnmount } from 'vue'
import { useRoute } from 'vue-router'
import { useAuth } from './composables/useAuth'
import { useI18n } from './composables/useI18n'
import FilterBar from './components/FilterBar.vue'
import ProfileMenu from './components/ProfileMenu.vue'
import ProfileDetailsModal from './components/ProfileDetailsModal.vue'
import TasksModal from './components/TasksModal.vue'
import LanguageSwitcher from './components/LanguageSwitcher.vue'

export default {
  name: 'App',
  components: {
    FilterBar,
    ProfileMenu,
    ProfileDetailsModal,
    TasksModal,
    LanguageSwitcher
  },
  setup() {
    // Task state is a single source of truth inside useAuth (survives locale changes)
    const {
      tasks, openTaskCount, loadTasks, addTask, deleteTask, toggleTask, notice, dismissNotice
    } = useAuth()
    const { t } = useI18n()
    const route = useRoute()
    const showProfileDetails = ref(false)
    const showTasks = ref(false)
    const menuOpen = ref(false)
    const headerRef = ref(null)
    const menuButtonRef = ref(null)

    const navItems = [
      { to: '/', label: 'nav.overview' },
      { to: '/inventory', label: 'nav.inventory' },
      { to: '/orders', label: 'nav.orders' },
      { to: '/spending', label: 'nav.finance' },
      { to: '/demand', label: 'nav.demandForecast' },
      { to: '/restocking', label: 'nav.restocking' },
      { to: '/reports', label: 'nav.reports' }
    ]

    // Close the mobile menu whenever the route changes
    watch(() => route.path, () => { menuOpen.value = false })

    const onKeydown = (event) => {
      if (event.key === 'Escape' && menuOpen.value) {
        menuOpen.value = false
        menuButtonRef.value?.focus()
      }
    }

    // Click outside the header closes the menu
    const onDocumentClick = (event) => {
      if (menuOpen.value && headerRef.value && !headerRef.value.contains(event.target)) {
        menuOpen.value = false
      }
    }

    onMounted(() => {
      loadTasks()
      document.addEventListener('keydown', onKeydown)
      document.addEventListener('click', onDocumentClick)
    })

    onBeforeUnmount(() => {
      document.removeEventListener('keydown', onKeydown)
      document.removeEventListener('click', onDocumentClick)
    })

    return {
      t,
      navItems,
      menuOpen,
      headerRef,
      menuButtonRef,
      showProfileDetails,
      showTasks,
      tasks,
      openTaskCount,
      addTask,
      deleteTask,
      toggleTask,
      notice,
      dismissNotice
    }
  }
}
</script>

<style>
:root {
  --bg: #0b1220;
  --surface: #111c33;
  --surface-2: #16233f;
  --border: #243556;
  --text: #e6ebf5;
  --text-muted: #8fa0bf;
  --accent: #f97316;
  --accent-hover: #fb923c;
  --accent-soft: rgba(249, 115, 22, 0.15);
  --on-accent: #0b1220;
  --success: #34d399;
  --info: #60a5fa;
  --warning: #fbbf24;
  --danger: #f87171;
  --success-soft: rgba(52, 211, 153, 0.15);
  --info-soft: rgba(96, 165, 250, 0.15);
  --warning-soft: rgba(251, 191, 36, 0.15);
  --danger-soft: rgba(248, 113, 113, 0.15);
  --shadow: 0 1px 3px rgba(0, 0, 0, 0.4);
  --overlay: rgba(2, 6, 16, 0.7);
  --header-h: 64px;
  color-scheme: dark;
  scrollbar-color: var(--border) var(--bg);
}

::-webkit-scrollbar {
  width: 10px;
  height: 10px;
}

::-webkit-scrollbar-track {
  background: var(--bg);
}

::-webkit-scrollbar-thumb {
  background: var(--border);
  border-radius: 6px;
}

::-webkit-scrollbar-thumb:hover {
  background: var(--text-muted);
}

:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}

* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
  background: var(--bg);
  color: var(--text);
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

.app {
  display: flex;
  flex-direction: column;
  min-height: 100vh;
  /* Allow the column to shrink below content width so children never force page overflow */
  min-width: 0;
}

.top-nav {
  background: var(--surface);
  border-bottom: 1px solid var(--border);
  box-shadow: var(--shadow);
  position: sticky;
  top: 0;
  z-index: 100;
}

/* The header has a fixed height at every width (nav collapses instead of wrapping),
   so FilterBar can rely on --header-h as its sticky offset. */
.nav-container {
  max-width: 1600px;
  margin: 0 auto;
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0 1.5rem;
  height: var(--header-h);
}

.nav-container > .nav-tabs {
  margin-left: auto;
  flex-shrink: 0;
}

.nav-actions {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  flex-shrink: 0;
}

.logo {
  display: flex;
  align-items: baseline;
  gap: 0.75rem;
  /* min-width:0 lets the brand truncate instead of forcing the header wider */
  min-width: 0;
  flex-shrink: 1;
}

.logo h1 {
  font-size: 1.25rem;
  font-weight: 700;
  color: var(--text);
  letter-spacing: -0.025em;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.subtitle {
  /* Hidden by default; only shown on wide screens where there is room */
  display: none;
  font-size: 0.813rem;
  color: var(--text-muted);
  font-weight: 400;
  padding-left: 0.75rem;
  border-left: 1px solid var(--border);
  white-space: nowrap;
}

@media (min-width: 1500px) {
  .subtitle {
    display: inline;
  }
}

.nav-tabs {
  display: flex;
  gap: 0.125rem;
}

.nav-tabs a {
  padding: 0.5rem 0.75rem;
  color: var(--text-muted);
  text-decoration: none;
  font-weight: 500;
  font-size: 0.875rem;
  white-space: nowrap;
  border-radius: 6px;
  transition: all 0.2s ease;
  position: relative;
}

.nav-tabs a:hover {
  color: var(--text);
  background: var(--surface-2);
}

.nav-tabs a.active {
  color: var(--accent);
  background: var(--accent-soft);
}

.nav-tabs a.active::after {
  content: '';
  position: absolute;
  bottom: -1px;
  left: 0;
  right: 0;
  height: 2px;
  background: var(--accent);
}

.menu-toggle {
  display: none;
  align-items: center;
  justify-content: center;
  width: 40px;
  height: 40px;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 8px;
  color: var(--text);
  cursor: pointer;
}

.menu-toggle:hover {
  background: var(--surface-2);
  border-color: var(--text-muted);
}

/* Collapse the nav into a menu button. 1100px is the width at which seven
   English labels + language switcher + profile button no longer fit one row. */
@media (max-width: 1100px) {
  .menu-toggle {
    display: inline-flex;
  }

  .nav-container > .nav-tabs {
    display: none;
    position: absolute;
    top: 100%;
    left: 0;
    right: 0;
    margin: 0;
    flex-direction: column;
    gap: 0.25rem;
    padding: 0.75rem 1rem;
    background: var(--surface);
    border-bottom: 1px solid var(--border);
    box-shadow: var(--shadow);
  }

  .nav-container > .nav-tabs.open {
    display: flex;
  }

  .nav-container > .nav-tabs a {
    padding: 0.75rem 1rem;
    font-size: 0.938rem;
  }

  /* The underline accent is for the horizontal bar only */
  .nav-tabs a.active::after {
    display: none;
  }

  .logo {
    flex: 1;
  }
}

@media (max-width: 640px) {
  .nav-container {
    padding: 0 0.75rem;
    gap: 0.5rem;
  }

  .logo h1 {
    font-size: 1.063rem;
  }
}

.main-content {
  flex: 1;
  max-width: 1600px;
  width: 100%;
  min-width: 0;
  margin: 0 auto;
  padding: 1.5rem 2rem;
}

/* Grid/flex children default to min-width:auto which lets wide content (tables,
   charts) stretch the page. Reset it so overflow stays inside containers. */
.main-content > *,
.card,
.stat-card {
  min-width: 0;
}

@media (max-width: 640px) {
  .main-content {
    padding: 1rem 0.75rem;
  }
}

.toast {
  position: fixed;
  right: 1rem;
  bottom: 1rem;
  max-width: min(420px, calc(100vw - 2rem));
  display: flex;
  align-items: flex-start;
  gap: 0.75rem;
  padding: 0.75rem 1rem;
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-left: 4px solid var(--info);
  border-radius: 8px;
  box-shadow: var(--shadow);
  color: var(--text);
  font-size: 0.875rem;
  z-index: 3000;
}

.toast-close {
  background: none;
  border: none;
  color: var(--text-muted);
  cursor: pointer;
  padding: 0.125rem;
  display: flex;
  flex-shrink: 0;
}

.toast-close:hover {
  color: var(--text);
}

.page-header {
  margin-bottom: 1.5rem;
}

.page-header h2 {
  font-size: 1.875rem;
  font-weight: 700;
  color: var(--text);
  margin-bottom: 0.375rem;
  letter-spacing: -0.025em;
}

.page-header p {
  color: var(--text-muted);
  font-size: 0.938rem;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(280px, 100%), 1fr));
  gap: 1.25rem;
  margin-bottom: 1.5rem;
}

.stat-card {
  background: var(--surface);
  padding: 1.25rem;
  border-radius: 10px;
  border: 1px solid var(--border);
  transition: all 0.2s ease;
}

.stat-card:hover {
  border-color: var(--border);
  box-shadow: var(--shadow);
}

.stat-label {
  color: var(--text-muted);
  font-size: 0.875rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  margin-bottom: 0.625rem;
}

.stat-value {
  font-size: 2.25rem;
  font-weight: 700;
  color: var(--text);
  letter-spacing: -0.025em;
}

.stat-card.warning .stat-value {
  color: var(--warning);
}

.stat-card.success .stat-value {
  color: var(--success);
}

.stat-card.danger .stat-value {
  color: var(--danger);
}

.stat-card.info .stat-value {
  color: var(--accent);
}

.card {
  background: var(--surface);
  border-radius: 10px;
  padding: 1.25rem;
  border: 1px solid var(--border);
  margin-bottom: 1.25rem;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1rem;
  padding-bottom: 0.875rem;
  border-bottom: 1px solid var(--border);
}

.card-title {
  font-size: 1.125rem;
  font-weight: 700;
  color: var(--text);
  letter-spacing: -0.025em;
}

.table-container {
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
}

thead {
  background: var(--surface-2);
  border-top: 1px solid var(--border);
  border-bottom: 1px solid var(--border);
}

th {
  text-align: left;
  padding: 0.5rem 0.75rem;
  font-weight: 600;
  color: var(--text-muted);
  font-size: 0.75rem;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

td {
  padding: 0.5rem 0.75rem;
  border-top: 1px solid var(--border);
  color: var(--text);
  font-size: 0.875rem;
}

tbody tr {
  transition: background-color 0.15s ease;
}

tbody tr:hover {
  background: var(--surface-2);
}

.badge {
  display: inline-block;
  padding: 0.313rem 0.75rem;
  border-radius: 6px;
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.025em;
}

.badge.success {
  background: var(--success-soft);
  color: var(--success);
}

.badge.warning {
  background: var(--warning-soft);
  color: var(--warning);
}

.badge.danger {
  background: var(--danger-soft);
  color: var(--danger);
}

.badge.info {
  background: var(--info-soft);
  color: var(--info);
}

.badge.increasing {
  background: var(--success-soft);
  color: var(--success);
}

.badge.decreasing {
  background: var(--danger-soft);
  color: var(--danger);
}

.badge.stable {
  background: var(--accent-soft);
  color: var(--accent);
}

.badge.high {
  background: var(--danger-soft);
  color: var(--danger);
}

.badge.medium {
  background: var(--warning-soft);
  color: var(--warning);
}

.badge.low {
  background: var(--info-soft);
  color: var(--info);
}

.loading {
  text-align: center;
  padding: 3rem;
  color: var(--text-muted);
  font-size: 0.938rem;
}

.error {
  background: var(--danger-soft);
  border: 1px solid var(--danger);
  color: var(--danger);
  padding: 1rem;
  border-radius: 8px;
  margin: 1rem 0;
  font-size: 0.938rem;
}
</style>
