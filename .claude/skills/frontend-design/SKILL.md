---
name: frontend-design
description: Redesign a Vue 3 app's UI into a modern, professional SaaS-style interface, with a vertical sidebar on the left instead of a top nav bar, clean card layouts, a consistent spacing and type scale, and design tokens. Use this skill whenever the user wants to restyle, modernize, polish or "make it look professional" in a Vue (or Vite + Vue) frontend, move navigation into a sidebar, unify inconsistent styling across views, or asks for a SaaS, admin or dashboard look, even if they don't say "redesign" or name this skill.
---

# Frontend design: Vue 3 SaaS redesign

Turn an existing Vue 3 app into a calm, professional SaaS interface, in the style of Linear, Vercel or Stripe dashboards, **without changing what the app does**. The redesign is visual and structural only. Data loading, routes, i18n keys, API calls and component logic stay as they are, so everything that worked before still works afterwards.

## Design direction (defaults)

Use these unless the user or the project asks for something else:

- **Layout:** a fixed vertical sidebar (about 240px) on the left holding the brand and the primary navigation, and a content column on the right. Page-level controls (global filters, language, user menu) go in a slim sticky top bar inside the content column, not in the sidebar.
- **Palette:** light and neutral. White surfaces, a very light gray canvas (`#f8fafc`-ish), a slightly tinted sidebar, slate text, and **one** accent color, used for active nav, primary buttons and focus rings. Status colors (green, blue, amber, red) are only for status.
- **Cards:** white, 1px subtle border, 12px radius, no heavy shadows. Elevation comes mostly from the border; use at most a faint shadow on hover for clickable cards.
- **Type:** the system font stack (or Inter if the app already loads it); page titles 24px/600, card titles 15–16px/600, body 14px, labels 12px. Use tabular numbers for figures.
- **Spacing:** one 4px-based scale (4, 8, 12, 16, 20, 24, 32, 40, 48). Every gap, padding and margin comes from it.

A restrained palette and consistent rhythm are what make an app read as "professional", more than any decoration. When in doubt, remove rather than add: drop gradients, emoji, uppercase everywhere and competing accent colors.

## Workflow

### 1. Survey before touching anything

Read enough to understand the shell and the styling surface:

- the router (`main.js` or `router/`): every route and its label,
- the root component (usually `App.vue`): header, nav, global styles, modals mounted at root,
- components rendered in the header (filters, language switcher, profile menu),
- one or two representative views, to see how cards, tables, stats and badges are built.

Then run the style audit to see how much hard-coded styling there is and where:

```bash
python3 <this-skill-dir>/scripts/audit_styles.py <app>/src
```

It lists hex colors, raw px values and `box-shadow`s per file, plus the most common colors overall. The common colors are the de facto palette; map them to tokens in step 2.

If the app is running, take a **before** screenshot of two or three key pages, so the result can be compared.

Read the project's own rules (`CLAUDE.md`, `client/CLAUDE.md`, contributing docs). Project conventions, such as "no emojis", a required subagent for `.vue` files or a comment style, override the defaults here.

### 2. Establish design tokens

Create one tokens stylesheet (for example `src/styles/tokens.css`) and import it once from the entry file. It defines CSS custom properties for color, spacing, radius, shadow, type and layout sizes. `references/patterns.md` has a ready-to-adapt token set.

Why tokens first: a redesign that sets values view by view drifts within an hour. With tokens, later steps are mostly swapping literals for `var(--…)`, and the next change of accent color is a one-line edit.

Map the audit's most common existing colors to tokens instead of inventing new ones where they're close. For example, if the app already uses Tailwind's slate grays, keep them as the neutral ramp.

### 3. Rebuild the app shell

Replace the top navigation with a sidebar layout. `references/patterns.md` has a complete shell template (the template, the nav-items array and the CSS). The key points:

- A CSS grid with columns `var(--sidebar-width) 1fr`. The sidebar is `position: sticky; top: 0; height: 100vh`, so it stays put while the content scrolls.
- The nav is driven by an array (`{ to, labelKey, icon }`) and rendered with `router-link`. Use the router's `active-class` or `exact-active-class`, or a `$route.path` check, and add `aria-current="page"` for the active item. Keep the root route exact-matched so it isn't always active.
- Give each nav item a small inline SVG icon (stroke icons with `currentColor`, 18px). Don't add an icon library unless the project already has one.
- Move header controls (filters, language switcher, profile menu) into a sticky top bar in the content column. **Move the existing components; don't rewrite them.** If a component had hard-coded offsets for the old header (such as `top: 70px`), fix those.
- Leave root-level modals and their props and events exactly as they were.
- Below about 900px, stack the layout: the sidebar becomes a horizontal, scrollable strip above the content. Only build a drawer or collapsible rail if the user asked for one.

Translate every new piece of text through the app's i18n function, if it has one. Add keys to every locale file rather than hard-coding English.

### 4. Restyle the shared primitives

Most apps define cards, tables, badges, buttons and form controls once in a global stylesheet (often `App.vue`'s unscoped `<style>`). Rewrite those globals against the tokens first, because that one change moves every view at once. `references/patterns.md` lists the target look for:

- page header (title, description, optional actions on the right)
- stat or KPI cards and the stats grid
- `.card`, `.card-header`, `.card-title`
- tables (sticky-feeling header row, row hover, right-aligned numbers)
- badges (soft background, sentence case, no heavy uppercase)
- buttons (primary, secondary, ghost) and focus rings
- selects and inputs
- loading, error and empty states

Keep the **existing class names** so the views pick up the new look without template changes.

### 5. Sweep each view and component

Go through the views and components one at a time:

- Replace hard-coded neutral colors, spacing, radii and shadows in scoped styles with tokens. Keep data-visualization colors (chart series, heat maps) unless they clash badly with the new palette, because they often carry meaning.
- Remove one-off margins that fight the grid. Spacing between sections comes from the layout (`gap`), not from each card.
- Fix anything that assumed the old full-width layout. The content column is now narrower by the sidebar's width, so check wide tables and multi-column grids.
- Don't touch `<script>` logic, props, emits or API calls. If a template change is needed, such as wrapping an element for layout, keep bindings and keys exactly as they were.

Re-run the audit at the end. Hard-coded values that remain should be deliberate, such as chart colors.

### 6. Verify in the browser

Build first (`npm run build` or `npx vite build`); a template error breaks the whole app. Then, with the dev server running:

1. Visit **every route** at desktop width (about 1400px) and take a screenshot. Check the active nav state, the top bar, card alignment and table overflow.
2. Check one or two pages at a narrow width (about 800px) for the stacked layout.
3. Exercise the interactive bits that live in the shell: change a global filter and see the data update, open the language switcher and switch language (longer translated labels must still fit in the sidebar), open the profile menu and its modals.
4. Read the console. There should be no new errors; errors that were already there before the redesign are not yours, so say so instead of hiding them.
5. Compare against the before screenshots and fix regressions.

Reset any viewport emulation when you finish.

### Regressions to expect

The sidebar takes about 240px from every page, so anything sized for the old full width is the first thing to break. Check these:

- **The top bar overflows.** Four or more filters plus the language and user menus rarely fit on one line at about 1400px. Before shrinking the filters, trim secondary chrome: hide the user's name next to the avatar below a breakpoint (the dropdown still shows it), tighten gaps, and drop fixed `min-width`s on selects.
- **Fixed-width table columns wrap.** Views using `table-layout: fixed` with px column widths were sized for the old cell padding. Widen identifier columns (order numbers, SKUs) and give them `white-space: nowrap`.
- **Big numbers overflow narrower stat cards**, especially in other locales (yen totals are about 40% longer than dollars). Make the card a container (`container-type: inline-size`) and size the value with `min(28px, 12.5cqi)`, rather than guessing breakpoints.
- **Grids drop to an orphan row.** A `repeat(auto-fit, minmax(220px, 1fr))` grid of 5 KPIs becomes 4 + 1 once the sidebar is added. Lower the minimum (about 180px) so they stay on one row.
- **Screenshots taken right after opening a modal or dropdown** may catch the fade-in and look as if nothing opened. Check the DOM, or take a second screenshot, before concluding something is broken.

## Guardrails

- **Behavior is out of scope.** Don't rename routes, change API calls, alter filter logic or "fix" data while redesigning. If you notice a functional bug, mention it to the user rather than folding it in.
- **No new dependencies** for styling (no Tailwind, UI kits or icon packs) unless the user asks. The result should be plain CSS the team can read.
- **Accessibility holds or improves:** visible `:focus-visible` rings, text contrast of 4.5:1 or better (gray-500 on white is the lightest acceptable body-text color), `aria-current` on the active nav link, and nav elements in a `<nav>` with an `aria-label`.
- **Comment what's non-obvious.** For example, why the sidebar is sticky rather than fixed, or why a z-index has a particular value.

## Report back

Tell the user:

- what changed structurally (shell, tokens) and where the tokens live,
- how to change the accent color or sidebar width (which token),
- anything left hard-coded on purpose,
- any functional issues you noticed but deliberately didn't fix,
- what was verified in the browser and what wasn't.
