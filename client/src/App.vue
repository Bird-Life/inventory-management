<template>
  <div class="app-shell" :class="{ 'sidebar-collapsed': isCollapsed }">
    <aside class="sidebar">
      <div class="sidebar-brand">
        <div class="brand-mark" aria-hidden="true">CC</div>
        <div class="brand-text">
          <span class="brand-name">{{ t('nav.companyName') }}</span>
          <span class="brand-sub">{{ t('nav.subtitle') }}</span>
        </div>
      </div>

      <nav class="sidebar-nav" :aria-label="t('nav.mainNavigation')">
        <router-link
          v-for="item in navItems"
          :key="item.to"
          :to="item.to"
          class="nav-item"
          :class="{ active: isActive(item.to) }"
          :aria-current="isActive(item.to) ? 'page' : undefined"
          :title="isCollapsed ? t(item.labelKey) : undefined"
        >
          <NavIcon :name="item.icon" />
          <span class="nav-label">{{ t(item.labelKey) }}</span>
        </router-link>
      </nav>

      <!-- Below 900px the rail is forced, so the toggle would do nothing -->
      <button
        v-if="!isNarrow"
        type="button"
        class="nav-item sidebar-toggle"
        :aria-expanded="!isCollapsed"
        :aria-label="isCollapsed ? t('nav.expandSidebar') : t('nav.collapseSidebar')"
        :title="isCollapsed ? t('nav.expandSidebar') : undefined"
        @click="toggleSidebar"
      >
        <NavIcon name="panel" />
        <span class="nav-label">{{ isCollapsed ? t('nav.expandSidebar') : t('nav.collapseSidebar') }}</span>
      </button>
    </aside>

    <div class="shell-main">
      <header class="topbar">
        <FilterBar />
        <div class="topbar-actions">
          <LanguageSwitcher />
          <ProfileMenu
            @show-profile-details="showProfileDetails = true"
            @show-tasks="showTasks = true"
          />
        </div>
      </header>
      <main class="main-content">
        <router-view />
      </main>
    </div>

    <ProfileDetailsModal
      :is-open="showProfileDetails"
      @close="showProfileDetails = false"
    />

    <TasksModal
      :is-open="showTasks"
      :tasks="tasks"
      @close="showTasks = false"
      @add-task="addTask"
      @delete-task="deleteTask"
      @toggle-task="toggleTask"
    />
  </div>
</template>

<script>
import { ref, onMounted, onBeforeUnmount, computed } from 'vue'
import { useRoute } from 'vue-router'
import { api } from './api'
import { useAuth } from './composables/useAuth'
import { useI18n } from './composables/useI18n'
import FilterBar from './components/FilterBar.vue'
import ProfileMenu from './components/ProfileMenu.vue'
import ProfileDetailsModal from './components/ProfileDetailsModal.vue'
import TasksModal from './components/TasksModal.vue'
import LanguageSwitcher from './components/LanguageSwitcher.vue'
import NavIcon from './components/NavIcon.vue'

export default {
  name: 'App',
  components: {
    FilterBar,
    ProfileMenu,
    ProfileDetailsModal,
    TasksModal,
    LanguageSwitcher,
    NavIcon
  },
  setup() {
    const { currentUser } = useAuth()
    const { t } = useI18n()
    const route = useRoute()

    // Sidebar collapse. The rail is icons-only:
    // - below 900px it is always collapsed (no room for labels; toggle hidden)
    // - below 1280px it collapses by default, unless the user has chosen otherwise
    // - a choice made with the toggle is remembered in localStorage and wins
    const SIDEBAR_PREF_KEY = 'sidebar-collapsed'
    const narrowQuery = window.matchMedia('(max-width: 900px)')
    const mediumQuery = window.matchMedia('(max-width: 1280px)')
    const isNarrow = ref(narrowQuery.matches)
    const isMedium = ref(mediumQuery.matches)
    const savedPref = localStorage.getItem(SIDEBAR_PREF_KEY)
    const userCollapsed = ref(savedPref === null ? null : savedPref === 'true')

    const isCollapsed = computed(() =>
      isNarrow.value || (userCollapsed.value ?? isMedium.value)
    )

    const toggleSidebar = () => {
      userCollapsed.value = !isCollapsed.value
      localStorage.setItem(SIDEBAR_PREF_KEY, String(userCollapsed.value))
    }

    const onNarrowChange = (e) => { isNarrow.value = e.matches }
    const onMediumChange = (e) => { isMedium.value = e.matches }
    narrowQuery.addEventListener('change', onNarrowChange)
    mediumQuery.addEventListener('change', onMediumChange)
    onBeforeUnmount(() => {
      narrowQuery.removeEventListener('change', onNarrowChange)
      mediumQuery.removeEventListener('change', onMediumChange)
    })

    // Sidebar navigation, in the same order as the old top nav
    const navItems = [
      { to: '/', labelKey: 'nav.overview', icon: 'home' },
      { to: '/inventory', labelKey: 'nav.inventory', icon: 'box' },
      { to: '/orders', labelKey: 'nav.orders', icon: 'cart' },
      { to: '/spending', labelKey: 'nav.finance', icon: 'dollar' },
      { to: '/demand', labelKey: 'nav.demandForecast', icon: 'trend' },
      { to: '/restocking', labelKey: 'nav.restocking', icon: 'truck' },
      { to: '/reports', labelKey: 'nav.reports', icon: 'chart' }
    ]

    // '/' must match exactly, otherwise Overview would be highlighted on every page
    const isActive = (to) => (to === '/' ? route.path === '/' : route.path.startsWith(to))
    const showProfileDetails = ref(false)
    const showTasks = ref(false)
    const apiTasks = ref([])

    // Merge mock tasks from currentUser with API tasks
    const tasks = computed(() => {
      return [...currentUser.value.tasks, ...apiTasks.value]
    })

    const loadTasks = async () => {
      try {
        apiTasks.value = await api.getTasks()
      } catch (err) {
        console.error('Failed to load tasks:', err)
      }
    }

    const addTask = async (taskData) => {
      try {
        const newTask = await api.createTask(taskData)
        // Add new task to the beginning of the array
        apiTasks.value.unshift(newTask)
      } catch (err) {
        console.error('Failed to add task:', err)
      }
    }

    const deleteTask = async (taskId) => {
      try {
        // Check if it's a mock task (from currentUser)
        const isMockTask = currentUser.value.tasks.some(t => t.id === taskId)

        if (isMockTask) {
          // Remove from mock tasks
          const index = currentUser.value.tasks.findIndex(t => t.id === taskId)
          if (index !== -1) {
            currentUser.value.tasks.splice(index, 1)
          }
        } else {
          // Remove from API tasks
          await api.deleteTask(taskId)
          apiTasks.value = apiTasks.value.filter(t => t.id !== taskId)
        }
      } catch (err) {
        console.error('Failed to delete task:', err)
      }
    }

    const toggleTask = async (taskId) => {
      try {
        // Check if it's a mock task (from currentUser)
        const mockTask = currentUser.value.tasks.find(t => t.id === taskId)

        if (mockTask) {
          // Toggle mock task status
          mockTask.status = mockTask.status === 'pending' ? 'completed' : 'pending'
        } else {
          // Toggle API task
          const updatedTask = await api.toggleTask(taskId)
          const index = apiTasks.value.findIndex(t => t.id === taskId)
          if (index !== -1) {
            apiTasks.value[index] = updatedTask
          }
        }
      } catch (err) {
        console.error('Failed to toggle task:', err)
      }
    }

    onMounted(loadTasks)

    return {
      t,
      navItems,
      isActive,
      isNarrow,
      isCollapsed,
      toggleSidebar,
      showProfileDetails,
      showTasks,
      tasks,
      addTask,
      deleteTask,
      toggleTask
    }
  }
}
</script>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: var(--font-sans);
  font-size: var(--text-base);
  background: var(--bg-canvas);
  color: var(--text);
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

/* ---------- App shell: sidebar + content column ---------- */
.app-shell {
  display: grid;
  /* minmax(0, ...) lets wide tables scroll inside the column instead of stretching the page */
  grid-template-columns: var(--sidebar-width) minmax(0, 1fr);
  min-height: 100vh;
  transition: grid-template-columns 0.2s ease;
}

.app-shell.sidebar-collapsed {
  grid-template-columns: var(--sidebar-collapsed-width) minmax(0, 1fr);
}

/* Sticky rather than fixed: it stays in the grid flow, so the content needs no offset */
.sidebar {
  position: sticky;
  top: 0;
  height: 100vh;
  display: flex;
  flex-direction: column;
  background: var(--bg-sidebar);
  border-right: 1px solid var(--border);
  padding: var(--space-4) var(--space-3);
  overflow-y: auto;
}

.sidebar-brand {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: var(--space-2) var(--space-2) var(--space-6);
}

.brand-mark {
  width: 32px;
  height: 32px;
  flex-shrink: 0;
  display: grid;
  place-items: center;
  border-radius: var(--radius-md);
  background: var(--gray-900);
  color: var(--gray-0);
  font-weight: 700;
  font-size: var(--text-xs);
  letter-spacing: 0.02em;
}

.brand-text {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.brand-name {
  font-weight: 600;
  font-size: var(--text-md);
  color: var(--text);
  line-height: 1.25;
}

.brand-sub {
  font-size: var(--text-xs);
  color: var(--text-muted);
  line-height: 1.4;
}

.sidebar-nav {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: var(--space-2) var(--space-3);
  border-radius: var(--radius-md);
  color: var(--text-secondary);
  text-decoration: none;
  font-size: var(--text-base);
  font-weight: 500;
  transition: background-color 0.15s ease, color 0.15s ease;
}

.nav-item svg {
  width: 18px;
  height: 18px;
  flex-shrink: 0;
  color: var(--text-muted);
  transition: color 0.15s ease;
}

.nav-item:hover {
  background: var(--bg-hover);
  color: var(--text);
}

.nav-item.active {
  background: var(--accent-soft);
  color: var(--accent);
}

.nav-item.active svg {
  color: var(--accent);
}

.nav-item:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

/* Toggle sits at the bottom of the rail and reuses the nav-item look */
.sidebar-toggle {
  margin-top: auto;
  width: 100%;
  border: none;
  background: none;
  font: inherit;
  cursor: pointer;
  text-align: left;
}

/* ---------- Icons-only rail ---------- */
.sidebar-collapsed .sidebar {
  padding-left: var(--space-2);
  padding-right: var(--space-2);
}

.sidebar-collapsed .sidebar-brand {
  justify-content: center;
  padding-left: 0;
  padding-right: 0;
}

/* Labels are hidden visually but stay readable by screen readers */
.sidebar-collapsed .brand-text,
.sidebar-collapsed .nav-label {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip: rect(0 0 0 0);
  white-space: nowrap;
}

.sidebar-collapsed .nav-item {
  justify-content: center;
  padding-left: 0;
  padding-right: 0;
}

/* Arrow in the panel icon points left when expanded; flip it to point right */
.sidebar-collapsed .sidebar-toggle svg {
  transform: scaleX(-1);
}

.shell-main {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

/* z-index 50: above page content, below dropdown menus (100+) and modals */
.topbar {
  position: sticky;
  top: 0;
  z-index: 50;
  min-height: var(--topbar-height);
  display: flex;
  align-items: center;
  gap: var(--space-4);
  padding: var(--space-3) var(--space-6);
  background: rgba(255, 255, 255, 0.85);
  backdrop-filter: saturate(180%) blur(8px);
  border-bottom: 1px solid var(--border);
}

.topbar-actions {
  margin-left: auto;
  display: flex;
  align-items: center;
  gap: var(--space-2);
}

.main-content {
  flex: 1;
  width: 100%;
  max-width: var(--content-max);
  margin: 0 auto;
  padding: var(--space-8);
}

@media (max-width: 900px) {
  /* The sidebar stays as the icons-only rail here (forced collapsed in App setup) */
  .topbar {
    position: static;
    flex-wrap: wrap;
    padding: var(--space-3) var(--space-4);
  }

  .main-content {
    padding: var(--space-5) var(--space-4);
  }
}

/* ---------- Page header ---------- */
.page-header {
  margin-bottom: var(--space-6);
}

.page-header h2 {
  font-size: var(--text-xl);
  font-weight: 600;
  color: var(--text);
  letter-spacing: -0.02em;
  margin-bottom: var(--space-1);
}

.page-header p {
  color: var(--text-muted);
  font-size: var(--text-base);
}

/* ---------- Stat cards ---------- */
.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: var(--space-4);
  margin-bottom: var(--space-6);
}

.stat-card {
  background: var(--bg-surface);
  padding: var(--space-5);
  border-radius: var(--radius-lg);
  border: 1px solid var(--border);
  box-shadow: var(--shadow-xs);
  transition: border-color 0.15s ease, box-shadow 0.15s ease;
}

.stat-card:hover {
  border-color: var(--border-strong);
}

.stat-label {
  color: var(--text-muted);
  font-size: var(--text-sm);
  font-weight: 500;
  margin-bottom: var(--space-2);
}

.stat-value {
  font-size: 28px;
  font-weight: 600;
  color: var(--text);
  letter-spacing: -0.02em;
  font-variant-numeric: tabular-nums;
}

/* Status stat cards: a colored dot before the label carries the status */
.stat-card.success .stat-label::before,
.stat-card.info .stat-label::before,
.stat-card.warning .stat-label::before,
.stat-card.danger .stat-label::before {
  content: '';
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  margin-right: var(--space-2);
  vertical-align: 1px;
}

.stat-card.success .stat-label::before { background: var(--success); }
.stat-card.info .stat-label::before { background: var(--accent); }
.stat-card.warning .stat-label::before { background: #f59e0b; }
.stat-card.danger .stat-label::before { background: #ef4444; }

/* ---------- Cards ---------- */
.card {
  background: var(--bg-surface);
  border-radius: var(--radius-lg);
  padding: var(--space-5) var(--space-6);
  border: 1px solid var(--border);
  box-shadow: var(--shadow-xs);
  margin-bottom: var(--space-6);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-3);
  margin-bottom: var(--space-4);
}

.card-title {
  font-size: var(--text-md);
  font-weight: 600;
  color: var(--text);
}

/* ---------- Tables ---------- */
/* Tables bleed to the card edges so rows read as a list */
.card .table-container {
  margin: 0 calc(var(--space-6) * -1) calc(var(--space-5) * -1);
}

.table-container {
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
  font-variant-numeric: tabular-nums;
}

thead {
  background: var(--gray-50);
}

th {
  text-align: left;
  padding: var(--space-2) var(--space-3);
  font-weight: 500;
  color: var(--text-muted);
  font-size: var(--text-xs);
  border-top: 1px solid var(--border);
  border-bottom: 1px solid var(--border);
  white-space: nowrap;
}

td {
  padding: var(--space-3);
  border-bottom: 1px solid var(--gray-100);
  color: var(--gray-700);
  font-size: var(--text-base);
}

th:first-child,
td:first-child {
  padding-left: var(--space-6);
}

th:last-child,
td:last-child {
  padding-right: var(--space-6);
}

tbody tr:last-child td {
  border-bottom: none;
}

tbody tr {
  transition: background-color 0.15s ease;
}

tbody tr:hover {
  background: var(--gray-50);
}

/* ---------- Badges ---------- */
.badge {
  display: inline-flex;
  align-items: center;
  padding: 2px var(--space-2);
  border-radius: 999px;
  font-size: var(--text-xs);
  font-weight: 500;
  line-height: 18px;
  text-transform: capitalize;
  white-space: nowrap;
}

.badge.success,
.badge.increasing {
  background: var(--success-soft);
  color: var(--success);
}

.badge.warning,
.badge.medium {
  background: var(--warning-soft);
  color: var(--warning);
}

.badge.danger,
.badge.decreasing,
.badge.high {
  background: var(--danger-soft);
  color: var(--danger);
}

.badge.info,
.badge.low {
  background: var(--info-soft);
  color: var(--info);
}

.badge.stable {
  background: var(--gray-100);
  color: var(--gray-600);
}

/* ---------- Form controls ---------- */
input[type="range"],
input[type="checkbox"] {
  accent-color: var(--accent);
}

button:focus-visible,
select:focus-visible,
input:focus-visible,
a:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

/* ---------- States ---------- */
.loading {
  text-align: center;
  padding: var(--space-12);
  color: var(--text-muted);
  font-size: var(--text-base);
}

.error {
  background: var(--danger-soft);
  border: 1px solid #fecaca;
  color: var(--danger);
  padding: var(--space-3) var(--space-4);
  border-radius: var(--radius-md);
  margin: var(--space-4) 0;
  font-size: var(--text-base);
}
</style>
