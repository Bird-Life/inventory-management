# Patterns for the SaaS redesign

Copy and adapt these patterns. Names are suggestions; keep the app's existing class names wherever views already use them.

Contents:
1. Design tokens
2. App shell (sidebar + top bar)
3. Nav icons
4. Shared primitives (page header, cards, stats, tables, badges, buttons, forms, states)

---

## 1. Design tokens (`src/styles/tokens.css`)

```css
:root {
  /* Neutrals (slate ramp) */
  --gray-0: #ffffff;
  --gray-25: #fcfcfd;
  --gray-50: #f8fafc;
  --gray-100: #f1f5f9;
  --gray-200: #e2e8f0;
  --gray-300: #cbd5e1;
  --gray-400: #94a3b8;
  --gray-500: #64748b;
  --gray-600: #475569;
  --gray-700: #334155;
  --gray-900: #0f172a;

  /* One accent. Change these three to rebrand. */
  --accent: #2563eb;
  --accent-hover: #1d4ed8;
  --accent-soft: #eff6ff;

  /* Status: text on a soft background */
  --success: #047857;  --success-soft: #ecfdf5;
  --info: #1d4ed8;     --info-soft: #eff6ff;
  --warning: #b45309;  --warning-soft: #fffbeb;
  --danger: #b91c1c;   --danger-soft: #fef2f2;

  /* Semantic surfaces */
  --bg-canvas: var(--gray-50);
  --bg-surface: var(--gray-0);
  --bg-sidebar: var(--gray-25);
  --bg-hover: var(--gray-100);
  --border: var(--gray-200);
  --border-strong: var(--gray-300);
  --text: var(--gray-900);
  --text-secondary: var(--gray-600);
  --text-muted: var(--gray-500);

  /* Spacing, 4px base */
  --space-1: 4px;  --space-2: 8px;  --space-3: 12px; --space-4: 16px;
  --space-5: 20px; --space-6: 24px; --space-8: 32px; --space-10: 40px; --space-12: 48px;

  /* Radius, shadow */
  --radius-sm: 6px;
  --radius-md: 8px;
  --radius-lg: 12px;
  --shadow-xs: 0 1px 2px rgba(15, 23, 42, 0.04);
  --shadow-md: 0 4px 12px rgba(15, 23, 42, 0.06);
  --shadow-pop: 0 10px 30px rgba(15, 23, 42, 0.12);
  --focus-ring: 0 0 0 3px rgba(37, 99, 235, 0.25);

  /* Type */
  --font-sans: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  --font-mono: ui-monospace, SFMono-Regular, Menlo, monospace;
  --text-xs: 12px; --text-sm: 13px; --text-base: 14px; --text-md: 15px;
  --text-lg: 18px; --text-xl: 24px; --text-2xl: 30px;

  /* Layout */
  --sidebar-width: 240px;
  --topbar-height: 60px;
  --content-max: 1440px;
}
```

Import it once from the entry file (for example `import './styles/tokens.css'` in `main.js`), before the app mounts.

---

## 2. App shell

### Template (root component)

```vue
<template>
  <div class="app-shell">
    <aside class="sidebar">
      <div class="sidebar-brand">
        <div class="brand-mark" aria-hidden="true">{{ brandInitials }}</div>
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
        >
          <NavIcon :name="item.icon" />
          <span>{{ t(item.labelKey) }}</span>
        </router-link>
      </nav>
    </aside>

    <div class="shell-main">
      <header class="topbar">
        <FilterBar />            <!-- existing component, moved -->
        <div class="topbar-actions">
          <LanguageSwitcher />   <!-- existing -->
          <ProfileMenu ... />    <!-- existing, same props/events -->
        </div>
      </header>
      <main class="main-content">
        <router-view />
      </main>
    </div>

    <!-- root-level modals stay exactly as they were -->
  </div>
</template>
```

```js
const navItems = [
  { to: '/', labelKey: 'nav.overview', icon: 'home' },
  { to: '/inventory', labelKey: 'nav.inventory', icon: 'box' },
  // ...one entry per existing top-nav link, same order
]
// Root must match exactly, or it would be highlighted on every page.
const isActive = (to) => (to === '/' ? route.path === '/' : route.path.startsWith(to))
```

Use `useRoute()` in `setup()`, or `$route` in the template.

### Shell CSS (global, unscoped)

```css
body { background: var(--bg-canvas); color: var(--text); font-family: var(--font-sans);
       font-size: var(--text-base); -webkit-font-smoothing: antialiased; }

.app-shell {
  display: grid;
  grid-template-columns: var(--sidebar-width) minmax(0, 1fr); /* minmax(0) lets wide tables scroll instead of stretching the page */
  min-height: 100vh;
}

/* Sticky, not fixed: it stays in the grid flow, so no margin-left hack is needed on the content */
.sidebar {
  position: sticky; top: 0; height: 100vh;
  display: flex; flex-direction: column;
  background: var(--bg-sidebar);
  border-right: 1px solid var(--border);
  padding: var(--space-4) var(--space-3);
  overflow-y: auto;
}

.sidebar-brand { display: flex; align-items: center; gap: var(--space-3);
                 padding: var(--space-2) var(--space-2) var(--space-5); }
.brand-mark { width: 32px; height: 32px; border-radius: var(--radius-md); flex-shrink: 0;
              display: grid; place-items: center; background: var(--gray-900); color: #fff;
              font-weight: 700; font-size: var(--text-sm); }
.brand-text { display: flex; flex-direction: column; min-width: 0; }
.brand-name { font-weight: 600; font-size: var(--text-md); color: var(--text); line-height: 1.2; }
.brand-sub { font-size: var(--text-xs); color: var(--text-muted); }

.sidebar-nav { display: flex; flex-direction: column; gap: 2px; }
.nav-item {
  display: flex; align-items: center; gap: var(--space-3);
  padding: var(--space-2) var(--space-3);
  border-radius: var(--radius-md);
  color: var(--text-secondary); text-decoration: none;
  font-size: var(--text-base); font-weight: 500;
  transition: background-color .15s, color .15s;
}
.nav-item svg { width: 18px; height: 18px; flex-shrink: 0; color: var(--text-muted); }
.nav-item:hover { background: var(--bg-hover); color: var(--text); }
.nav-item.active { background: var(--accent-soft); color: var(--accent); }
.nav-item.active svg { color: var(--accent); }
.nav-item:focus-visible { outline: none; box-shadow: var(--focus-ring); }

.shell-main { display: flex; flex-direction: column; min-width: 0; }

.topbar {
  position: sticky; top: 0; z-index: 50;   /* below dropdowns and modals, above page content */
  min-height: var(--topbar-height);
  display: flex; align-items: center; gap: var(--space-4);
  padding: var(--space-3) var(--space-8);
  background: rgba(255, 255, 255, 0.85);
  backdrop-filter: saturate(180%) blur(8px);
  border-bottom: 1px solid var(--border);
}
.topbar-actions { margin-left: auto; display: flex; align-items: center; gap: var(--space-3); }

.main-content { width: 100%; max-width: var(--content-max); margin: 0 auto;
                padding: var(--space-8); }

@media (max-width: 900px) {
  .app-shell { grid-template-columns: 1fr; }
  .sidebar { position: static; height: auto; flex-direction: row; align-items: center;
             gap: var(--space-4); padding: var(--space-2) var(--space-4);
             border-right: none; border-bottom: 1px solid var(--border); overflow-x: auto; }
  .sidebar-brand { padding: 0; }
  .brand-text { display: none; }
  .sidebar-nav { flex-direction: row; }
  .nav-item { white-space: nowrap; }
  .topbar { position: static; flex-wrap: wrap; padding: var(--space-3) var(--space-4); }
  .main-content { padding: var(--space-5) var(--space-4); }
}
```

If a moved header component was sticky at its old offset (for example `position: sticky; top: 70px`), make it static. The top bar owns stickiness now.

---

## 3. Nav icons

A tiny functional component keeps the template clean and adds no dependency. Use 24×24 stroke icons with `fill="none" stroke="currentColor" stroke-width="1.75"`, rendered at 18px.

```js
// components/NavIcon.vue (or inline in the root component)
import { h } from 'vue'
const PATHS = {
  home: 'M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z',
  box: 'M21 8 12 3 3 8v8l9 5 9-5zM3 8l9 5 9-5M12 13v8',
  cart: 'M3 4h2l2.4 11.2a1 1 0 0 0 1 .8h9.2a1 1 0 0 0 1-.8L21 8H6.2M9 20h.01M18 20h.01',
  dollar: 'M12 3v18M16.5 7.5c0-1.9-2-3-4.5-3s-4.5 1.2-4.5 3.2 2 2.8 4.5 3.3 4.5 1.3 4.5 3.4-2 3.1-4.5 3.1-4.5-1.1-4.5-3',
  trend: 'M3 17l6-6 4 4 8-8M15 7h6v6',
  truck: 'M3 6h11v10H3zM14 10h4l3 3v3h-7M7.5 19a1.5 1.5 0 1 0 0-.01M17.5 19a1.5 1.5 0 1 0 0-.01',
  chart: 'M4 20V10M10 20V4M16 20v-7M22 20H2',
  list: 'M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01',
  settings: 'M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z'
}
export default {
  name: 'NavIcon',
  props: { name: { type: String, required: true } },
  setup(props) {
    return () => h('svg', { viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor',
      'stroke-width': 1.75, 'stroke-linecap': 'round', 'stroke-linejoin': 'round', 'aria-hidden': 'true' },
      [h('path', { d: PATHS[props.name] || PATHS.list })])
  }
}
```

Pick the icon by what the page does, not by its name: inventory → box, orders → cart, finance → dollar, forecasts → trend, restocking or shipping → truck, reports → chart.

---

## 4. Shared primitives

Rewrite the app's existing global classes to this look. Keep the class names.

```css
/* Page header */
.page-header { display: flex; align-items: flex-end; justify-content: space-between;
               gap: var(--space-4); margin-bottom: var(--space-6); }
.page-header h2 { font-size: var(--text-xl); font-weight: 600; letter-spacing: -0.02em;
                  color: var(--text); margin-bottom: var(--space-1); }
.page-header p { color: var(--text-muted); font-size: var(--text-base); }

/* Stat / KPI cards */
.stats-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
              gap: var(--space-4); margin-bottom: var(--space-6); }
.stat-card { background: var(--bg-surface); border: 1px solid var(--border);
             border-radius: var(--radius-lg); padding: var(--space-5); box-shadow: var(--shadow-xs); }
.stat-label { font-size: var(--text-sm); font-weight: 500; color: var(--text-muted);
              margin-bottom: var(--space-2); }          /* sentence case, not uppercase */
.stat-value { font-size: 28px; font-weight: 600; letter-spacing: -0.02em; color: var(--text);
              font-variant-numeric: tabular-nums; }
/* Status-colored stat cards: color a small marker, not the whole number */
.stat-card.success .stat-label::before,
.stat-card.info .stat-label::before,
.stat-card.warning .stat-label::before,
.stat-card.danger .stat-label::before { content: ''; display: inline-block; width: 8px; height: 8px;
  border-radius: 50%; margin-right: var(--space-2); vertical-align: 1px; }
.stat-card.success .stat-label::before { background: var(--success); }
/* ...info, warning, danger likewise */

/* Cards */
.card { background: var(--bg-surface); border: 1px solid var(--border);
        border-radius: var(--radius-lg); padding: var(--space-5) var(--space-6);
        box-shadow: var(--shadow-xs); margin-bottom: var(--space-6); }
.card-header { display: flex; align-items: center; justify-content: space-between;
               gap: var(--space-3); margin-bottom: var(--space-4); }  /* no divider line; spacing separates */
.card-title { font-size: var(--text-md); font-weight: 600; color: var(--text); }

/* Tables: bleed to the card edges so rows feel like a list */
.card .table-container { margin: 0 calc(var(--space-6) * -1); }
table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
thead { background: var(--gray-50); }
th { text-align: left; padding: var(--space-2) var(--space-6); font-size: var(--text-xs);
     font-weight: 500; color: var(--text-muted); border-bottom: 1px solid var(--border);
     white-space: nowrap; }
td { padding: var(--space-3) var(--space-6); font-size: var(--text-base); color: var(--gray-700);
     border-bottom: 1px solid var(--gray-100); }
tbody tr:last-child td { border-bottom: none; }
tbody tr:hover { background: var(--gray-50); }

/* Badges: soft, sentence case */
.badge { display: inline-flex; align-items: center; gap: var(--space-1);
         padding: 2px var(--space-2); border-radius: 999px; font-size: var(--text-xs);
         font-weight: 500; line-height: 18px; text-transform: capitalize; }
.badge.success { background: var(--success-soft); color: var(--success); }
.badge.info    { background: var(--info-soft);    color: var(--info); }
.badge.warning { background: var(--warning-soft); color: var(--warning); }
.badge.danger  { background: var(--danger-soft);  color: var(--danger); }

/* Buttons */
.btn { display: inline-flex; align-items: center; gap: var(--space-2); height: 36px;
       padding: 0 var(--space-4); border-radius: var(--radius-md); font-size: var(--text-base);
       font-weight: 500; border: 1px solid transparent; cursor: pointer; }
.btn-primary { background: var(--accent); color: #fff; }
.btn-primary:hover { background: var(--accent-hover); }
.btn-secondary { background: var(--bg-surface); color: var(--text); border-color: var(--border-strong); }
.btn-secondary:hover { background: var(--bg-hover); }
.btn:disabled { opacity: .5; cursor: not-allowed; }
.btn:focus-visible, select:focus-visible, input:focus-visible { outline: none; box-shadow: var(--focus-ring); }

/* Form controls */
select, input[type="text"], input[type="number"], input[type="search"] {
  height: 34px; padding: 0 var(--space-3); border: 1px solid var(--border-strong);
  border-radius: var(--radius-md); background: var(--bg-surface); color: var(--text);
  font: inherit; font-size: var(--text-sm); }
input[type="range"], input[type="checkbox"] { accent-color: var(--accent); }

/* States */
.loading { padding: var(--space-12); text-align: center; color: var(--text-muted); }
.error { background: var(--danger-soft); color: var(--danger); border: 1px solid #fecaca;
         border-radius: var(--radius-md); padding: var(--space-3) var(--space-4); }
```

### Layout rules of thumb

- Space between sibling sections: `var(--space-6)`. Inside a card: `var(--space-4)`. Between a label and its value: `var(--space-2)`.
- Grids of cards use `gap`, never margins on the cards themselves.
- Right-align numeric columns, and use `font-variant-numeric: tabular-nums` so digits line up.
- One primary button per view. Everything else is secondary or ghost.
