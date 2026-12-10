<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else>
      <div class="card budget-card">
        <div class="budget-row">
          <label for="budget-slider" class="budget-label">{{ t('restocking.budget') }}</label>
          <span class="budget-value">{{ formatMoney(budget) }}</span>
        </div>
        <input
          id="budget-slider"
          v-model.number="budget"
          class="budget-slider"
          type="range"
          min="0"
          :max="maxBudget"
          :step="BUDGET_STEP"
        />
        <div class="budget-scale">
          <span>{{ formatMoney(0) }}</span>
          <span>{{ formatMoney(maxBudget) }}</span>
        </div>
        <p class="budget-hint">{{ t('restocking.budgetHint') }}</p>
      </div>

      <div class="restock-layout">
        <div class="card">
          <div class="card-header">
            <h3 class="card-title">{{ t('restocking.recommendations') }} ({{ recommendations.length }})</h3>
          </div>
          <p v-if="recommendations.length === 0" class="empty">{{ t('restocking.noRecommendations') }}</p>
          <div v-else class="table-container">
            <table>
              <thead>
                <tr>
                  <th class="col-check">{{ t('restocking.table.include') }}</th>
                  <th>{{ t('restocking.table.item') }}</th>
                  <th>{{ t('restocking.table.trend') }}</th>
                  <th class="num">{{ t('restocking.table.growth') }}</th>
                  <th class="num">{{ t('restocking.table.quantity') }}</th>
                  <th class="num">{{ t('restocking.table.unitCost') }}</th>
                  <th class="num">{{ t('restocking.table.lineTotal') }}</th>
                  <th class="num">{{ t('restocking.table.leadTime') }}</th>
                </tr>
              </thead>
              <tbody>
                <tr
                  v-for="rec in recommendations"
                  :key="rec.item_sku"
                  :class="{ excluded: excludedSkus.has(rec.item_sku) }"
                >
                  <td class="col-check">
                    <input
                      type="checkbox"
                      :checked="!excludedSkus.has(rec.item_sku)"
                      :aria-label="rec.item_name"
                      @change="toggleItem(rec.item_sku)"
                    />
                  </td>
                  <td>
                    <div class="item-name">{{ translateProductName(rec.item_name) }}</div>
                    <div class="item-sku">{{ rec.item_sku }}</div>
                  </td>
                  <td><span :class="['badge', rec.trend]">{{ t(`trends.${rec.trend}`) }}</span></td>
                  <td class="num">{{ formatGrowth(rec.growth) }}</td>
                  <td class="num">
                    {{ rec.quantity.toLocaleString() }}
                    <span v-if="rec.partial" class="partial">{{ t('restocking.partial') }}</span>
                  </td>
                  <td class="num">{{ formatMoney(rec.unit_cost, 2) }}</td>
                  <td class="num"><strong>{{ formatMoney(rec.line_total) }}</strong></td>
                  <td class="num">{{ t('restocking.days', { count: rec.lead_time_days }) }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        <div class="card summary-card">
          <div class="card-header">
            <h3 class="card-title">{{ t('restocking.summary') }}</h3>
          </div>
          <dl class="summary-list">
            <div>
              <dt>{{ t('restocking.budget') }}</dt>
              <dd>{{ formatMoney(budget) }}</dd>
            </div>
            <div>
              <dt>{{ t('restocking.selectedTotal') }}</dt>
              <dd><strong>{{ formatMoney(selectedTotal) }}</strong></dd>
            </div>
            <div>
              <dt>{{ t('restocking.remaining') }}</dt>
              <dd>{{ formatMoney(budget - selectedTotal) }}</dd>
            </div>
            <div>
              <dt>{{ t('restocking.leadTime') }}</dt>
              <dd>{{ selectedItems.length ? t('restocking.days', { count: orderLeadTime }) : '-' }}</dd>
            </div>
          </dl>
          <p class="selected-count">{{ t('restocking.itemsSelected', { count: selectedItems.length }) }}</p>
          <button
            class="place-order"
            :disabled="selectedItems.length === 0 || submitting"
            @click="placeOrder"
          >
            {{ submitting ? t('restocking.placing') : t('restocking.placeOrder') }}
          </button>

          <div v-if="lastOrder" class="notice success" role="status">
            {{ t('restocking.success', { number: lastOrder.order_number, date: formatDate(lastOrder.expected_delivery) }) }}
            <router-link to="/orders">{{ t('restocking.viewOrders') }}</router-link>
          </div>
          <div v-if="submitError" class="notice failure" role="alert">
            {{ t('restocking.error') }}: {{ submitError }}
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, onMounted } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrency, formatCurrencyWithDecimals } from '../utils/currency'

// Slider granularity in USD; the budget max is rounded up to this many steps.
const BUDGET_STEP = 500
const BUDGET_ROUNDING = 1000

export default {
  name: 'Restocking',
  setup() {
    const { t, currentCurrency, currentLocale, translateProductName } = useI18n()

    const loading = ref(true)
    const error = ref(null)
    const forecasts = ref([])
    const budget = ref(0)
    const excludedSkus = ref(new Set())
    const submitting = ref(false)
    const submitError = ref(null)
    const lastOrder = ref(null)

    // Highest useful budget: enough to restock every forecast item in full.
    const maxBudget = computed(() => {
      const fullCost = forecasts.value.reduce((sum, f) => sum + f.forecasted_demand * f.unit_cost, 0)
      return Math.max(BUDGET_ROUNDING, Math.ceil(fullCost / BUDGET_ROUNDING) * BUDGET_ROUNDING)
    })

    // Recommendation: rank items by forecast growth (fastest-growing first) and
    // restock each one to its full forecasted demand while the budget allows.
    // The first item that doesn't fully fit gets as many units as remain
    // affordable, and everything ranked below it is left out. Unchecked items
    // stay in this list (so they can be re-checked) and are simply not ordered.
    const recommendations = computed(() => {
      const ranked = forecasts.value
        .map(f => ({ ...f, growth: (f.forecasted_demand - f.current_demand) / f.current_demand }))
        .sort((a, b) => b.growth - a.growth)

      const result = []
      let remaining = budget.value
      for (const f of ranked) {
        const fullCost = f.forecasted_demand * f.unit_cost
        if (fullCost <= remaining) {
          result.push(toRecommendation(f, f.forecasted_demand, false))
          remaining -= fullCost
          continue
        }
        // Small epsilon guards against float error such as 99.99999 / 3.75
        const affordable = Math.floor((remaining + 1e-9) / f.unit_cost)
        if (affordable > 0) result.push(toRecommendation(f, affordable, true))
        break
      }
      return result
    })

    const toRecommendation = (f, quantity, partial) => ({
      item_sku: f.item_sku,
      item_name: f.item_name,
      trend: f.trend,
      growth: f.growth,
      unit_cost: f.unit_cost,
      lead_time_days: f.lead_time_days,
      quantity,
      partial,
      line_total: Math.round(quantity * f.unit_cost * 100) / 100
    })

    const selectedItems = computed(() =>
      recommendations.value.filter(r => !excludedSkus.value.has(r.item_sku))
    )

    const selectedTotal = computed(() =>
      selectedItems.value.reduce((sum, r) => sum + r.line_total, 0)
    )

    // The order ships complete, so it arrives when its slowest item does.
    const orderLeadTime = computed(() =>
      Math.max(0, ...selectedItems.value.map(r => r.lead_time_days))
    )

    const toggleItem = (sku) => {
      // Replace the Set so Vue picks up the change
      const next = new Set(excludedSkus.value)
      next.has(sku) ? next.delete(sku) : next.add(sku)
      excludedSkus.value = next
    }

    const placeOrder = async () => {
      submitting.value = true
      submitError.value = null
      lastOrder.value = null
      try {
        // Only SKUs and quantities are sent; the server prices the order itself.
        lastOrder.value = await api.createRestockOrder({
          budget: budget.value,
          items: selectedItems.value.map(r => ({ item_sku: r.item_sku, quantity: r.quantity }))
        })
        excludedSkus.value = new Set()
      } catch (err) {
        submitError.value = err.response?.data?.detail || err.message
      } finally {
        submitting.value = false
      }
    }

    const loadForecasts = async () => {
      try {
        loading.value = true
        forecasts.value = await api.getDemandForecasts()
        // Start halfway, snapped to the slider step
        budget.value = Math.round(maxBudget.value / 2 / BUDGET_STEP) * BUDGET_STEP
      } catch (err) {
        error.value = 'Failed to load demand forecasts: ' + err.message
      } finally {
        loading.value = false
      }
    }

    const formatMoney = (amount, decimals = 0) =>
      decimals
        ? formatCurrencyWithDecimals(amount, currentCurrency.value, decimals)
        : formatCurrency(amount, currentCurrency.value)

    const formatGrowth = (growth) => {
      const pct = (growth * 100).toFixed(1)
      return growth > 0 ? `+${pct}%` : `${pct}%`
    }

    const formatDate = (dateString) => {
      const locale = currentLocale.value === 'ja' ? 'ja-JP' : 'en-US'
      // Parse as local date: new Date('YYYY-MM-DD') is UTC and can show the previous day
      const [y, m, d] = dateString.split('-').map(Number)
      return new Date(y, m - 1, d).toLocaleDateString(locale, { year: 'numeric', month: 'short', day: 'numeric' })
    }

    onMounted(loadForecasts)

    return {
      t,
      translateProductName,
      BUDGET_STEP,
      loading,
      error,
      budget,
      maxBudget,
      recommendations,
      excludedSkus,
      selectedItems,
      selectedTotal,
      orderLeadTime,
      submitting,
      submitError,
      lastOrder,
      toggleItem,
      placeOrder,
      formatMoney,
      formatGrowth,
      formatDate
    }
  }
}
</script>

<style scoped>
.budget-card {
  margin-bottom: 1.5rem;
}

.budget-row {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 0.75rem;
}

.budget-label {
  font-size: var(--text-sm);
  font-weight: 500;
  color: var(--text-muted);
}

.budget-value {
  font-size: 1.75rem;
  font-weight: 700;
  color: var(--gray-900);
}

.budget-slider {
  width: 100%;
  accent-color: var(--gray-900);
  cursor: pointer;
}

.budget-scale {
  display: flex;
  justify-content: space-between;
  font-size: 0.75rem;
  color: var(--gray-400);
  margin-top: 0.25rem;
}

.budget-hint {
  margin: 0.75rem 0 0;
  font-size: 0.875rem;
  color: var(--gray-500);
}

.restock-layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 300px;
  gap: 1.5rem;
  align-items: start;
}

@media (max-width: 1100px) {
  .restock-layout {
    grid-template-columns: 1fr;
  }
}

.empty {
  color: var(--gray-500);
  padding: 1rem 0;
  margin: 0;
}

.num {
  text-align: right;
  white-space: nowrap;
}

.col-check {
  width: 64px;
  text-align: center;
}

.col-check input {
  width: 16px;
  height: 16px;
  cursor: pointer;
  accent-color: var(--gray-900);
}

tr.excluded td {
  color: var(--gray-400);
}

tr.excluded .badge {
  opacity: 0.5;
}

.item-name {
  font-weight: 500;
  color: var(--gray-900);
}

tr.excluded .item-name {
  color: var(--gray-400);
  text-decoration: line-through;
}

.item-sku {
  font-size: 0.75rem;
  color: var(--gray-500);
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
}

.partial {
  display: inline-block;
  margin-left: 0.375rem;
  font-size: 0.6875rem;
  font-weight: 600;
  text-transform: uppercase;
  color: #b45309;
  background: #fffbeb;
  border: 1px solid #fde68a;
  padding: 0 0.375rem;
  border-radius: 4px;
}

.summary-card {
  position: sticky;
  top: 1rem;
}

.summary-list {
  margin: 0;
}

.summary-list div {
  display: flex;
  justify-content: space-between;
  padding: 0.625rem 0;
  border-bottom: 1px solid var(--gray-100);
  font-size: 0.9375rem;
}

.summary-list dt {
  color: var(--gray-500);
}

.summary-list dd {
  margin: 0;
  color: var(--gray-900);
}

.selected-count {
  font-size: 0.8125rem;
  color: var(--gray-500);
  margin: 0.75rem 0;
}

.place-order {
  width: 100%;
  padding: 0.75rem 1rem;
  background: var(--gray-900);
  color: white;
  border: none;
  border-radius: 8px;
  font-size: 0.9375rem;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.2s ease;
}

.place-order:hover:not(:disabled) {
  background: var(--gray-900);
}

.place-order:disabled {
  background: var(--gray-300);
  cursor: not-allowed;
}

.notice {
  margin-top: 1rem;
  padding: 0.75rem 1rem;
  border-radius: 8px;
  font-size: 0.875rem;
}

.notice.success {
  background: #f0fdf4;
  border: 1px solid #bbf7d0;
  color: #166534;
}

.notice.success a {
  display: block;
  margin-top: 0.375rem;
  color: #166534;
  font-weight: 600;
}

.notice.failure {
  background: #fef2f2;
  border: 1px solid #fecaca;
  color: #991b1b;
}
</style>
