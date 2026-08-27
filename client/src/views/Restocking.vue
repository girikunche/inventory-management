<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div v-if="loading && !hasLoadedOnce" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else>
      <div class="card budget-card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.budgetLabel') }}</h3>
          <span class="budget-value">{{ currencySymbol }}{{ budget.toLocaleString() }}</span>
        </div>
        <input
          type="range"
          class="budget-slider"
          min="0"
          max="15000"
          step="250"
          v-model.number="budget"
          @change="loadRecommendations"
        />
        <div class="budget-range-labels">
          <span>{{ currencySymbol }}0</span>
          <span>{{ currencySymbol }}15,000</span>
        </div>
      </div>

      <div class="stats-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.totalCost') }}</div>
          <div class="stat-value">{{ currencySymbol }}{{ totalCost.toLocaleString() }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.remainingBudget') }}</div>
          <div class="stat-value">{{ currencySymbol }}{{ remainingBudget.toLocaleString() }}</div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.recommendedItems') }} ({{ recommendations.length }})</h3>
        </div>

        <div v-if="recommendations.length === 0" class="empty-state">
          {{ t('restocking.noRecommendations') }}
        </div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.item') }}</th>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.trend') }}</th>
                <th>{{ t('restocking.table.currentStock') }}</th>
                <th>{{ t('restocking.table.reorderPoint') }}</th>
                <th>{{ t('restocking.table.recommendedQty') }}</th>
                <th>{{ t('restocking.table.unitCost') }}</th>
                <th>{{ t('restocking.table.estimatedCost') }}</th>
                <th>{{ t('restocking.table.priority') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in recommendations" :key="item.item_sku">
                <td>{{ translateProductName(item.item_name) }}</td>
                <td><strong>{{ item.item_sku }}</strong></td>
                <td>
                  <span :class="['badge', item.trend]">{{ t(`trends.${item.trend}`) }}</span>
                </td>
                <td>{{ item.quantity_on_hand }}</td>
                <td>{{ item.reorder_point }}</td>
                <td><strong>{{ item.recommended_quantity }}</strong></td>
                <td>{{ currencySymbol }}{{ item.unit_cost.toFixed(2) }}</td>
                <td><strong>{{ currencySymbol }}{{ item.estimated_cost.toLocaleString() }}</strong></td>
                <td>
                  <span :class="['badge', item.priority]">{{ t(`priority.${item.priority}`) }}</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <div v-if="submitted" class="confirmation-banner">
          {{ t('restocking.orderConfirmation', { count: submittedCount }) }}
        </div>

        <div class="place-order-row">
          <button
            v-if="!submitted"
            class="place-order-btn"
            :disabled="recommendations.length === 0 || submitting"
            @click="placeOrder"
          >
            {{ submitting ? t('restocking.placingOrder') : t('restocking.placeOrder') }}
          </button>
          <button v-else class="place-order-btn secondary" @click="resetRestock">
            {{ t('restocking.startNewRestock') }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, onMounted, computed } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'

export default {
  name: 'Restocking',
  setup() {
    const { t, currentCurrency, translateProductName } = useI18n()

    const currencySymbol = computed(() => {
      return currentCurrency.value === 'JPY' ? '¥' : '$'
    })

    const loading = ref(true)
    const hasLoadedOnce = ref(false)
    const error = ref(null)

    const budget = ref(5000)
    const recommendations = ref([])
    const totalCost = ref(0)
    const remainingBudget = ref(0)

    const submitting = ref(false)
    const submitted = ref(false)
    const submittedCount = ref(0)

    const loadRecommendations = async () => {
      try {
        loading.value = true
        error.value = null
        const data = await api.getRestockRecommendations(budget.value)
        recommendations.value = data.items
        totalCost.value = data.total_cost
        remainingBudget.value = data.remaining_budget
      } catch (err) {
        error.value = 'Failed to load restock recommendations: ' + err.message
      } finally {
        loading.value = false
        hasLoadedOnce.value = true
      }
    }

    const placeOrder = async () => {
      try {
        submitting.value = true
        const payload = {
          budget: budget.value,
          items: recommendations.value.map(item => ({
            item_sku: item.item_sku,
            item_name: item.item_name,
            quantity: item.recommended_quantity,
            unit_cost: item.unit_cost
          }))
        }
        const created = await api.placeRestockOrder(payload)
        submittedCount.value = created.length
        submitted.value = true
      } catch (err) {
        error.value = 'Failed to place restocking order: ' + err.message
      } finally {
        submitting.value = false
      }
    }

    const resetRestock = () => {
      submitted.value = false
      submittedCount.value = 0
      loadRecommendations()
    }

    onMounted(loadRecommendations)

    return {
      t,
      currencySymbol,
      translateProductName,
      loading,
      hasLoadedOnce,
      error,
      budget,
      recommendations,
      totalCost,
      remainingBudget,
      submitting,
      submitted,
      submittedCount,
      loadRecommendations,
      placeOrder,
      resetRestock
    }
  }
}
</script>

<style scoped>
.budget-card {
  margin-bottom: 1.25rem;
}

.budget-value {
  font-size: 1.5rem;
  font-weight: 700;
  color: #0f172a;
}

.budget-slider {
  width: 100%;
  accent-color: #3b82f6;
  height: 6px;
  margin: 0.5rem 0;
}

.budget-range-labels {
  display: flex;
  justify-content: space-between;
  color: #64748b;
  font-size: 0.8rem;
}

.empty-state {
  padding: 2rem;
  text-align: center;
  color: #64748b;
  font-size: 0.938rem;
}

.confirmation-banner {
  margin-top: 1rem;
  padding: 0.875rem 1rem;
  background: #d1fae5;
  color: #065f46;
  border: 1px solid #a7f3d0;
  border-radius: 8px;
  font-size: 0.9rem;
  font-weight: 500;
}

.place-order-row {
  display: flex;
  justify-content: flex-end;
  margin-top: 1.25rem;
}

.place-order-btn {
  padding: 0.75rem 1.75rem;
  border: none;
  border-radius: 8px;
  background: linear-gradient(135deg, #3b82f6, #2563eb);
  color: white;
  font-weight: 600;
  font-size: 0.938rem;
  cursor: pointer;
  transition: opacity 0.2s ease;
}

.place-order-btn:hover:not(:disabled) {
  opacity: 0.9;
}

.place-order-btn:disabled {
  background: #cbd5e1;
  cursor: not-allowed;
}

.place-order-btn.secondary {
  background: #f1f5f9;
  color: #334155;
}
</style>
