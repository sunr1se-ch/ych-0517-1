<template>
  <div>
    <div class="card">
      <h2 class="card-title">批次列表</h2>

      <div class="tabs">
        <div
          v-for="tab in statusTabs"
          :key="tab.value"
          class="tab"
          :class="{ active: currentStatus === tab.value }"
          @click="currentStatus = tab.value"
        >
          {{ tab.label }}
          <span v-if="tab.count > 0" class="badge-pending" :class="{ 'badge-pending-highlight': tab.value === 'pending_equalization' }">{{ tab.count }}</span>
        </div>
      </div>

      <div v-if="loading" class="loading">加载中...</div>

      <div v-else-if="batches.length === 0" class="empty-state">
        <div class="empty-state-icon">🍃</div>
        <p>暂无批次数据</p>
        <router-link to="/batch/new" class="btn btn-primary" style="margin-top: 16px;">登记第一批鲜叶</router-link>
      </div>

      <table v-else>
        <thead>
          <tr>
            <th>批次号</th>
            <th>品种</th>
            <th>重量(kg)</th>
            <th>目标萎凋(h)</th>
            <th>已萎凋(h)</th>
            <th>含水率差(%)</th>
            <th>最新卷曲度(%)</th>
            <th>状态</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          <template v-for="batch in batches" :key="batch.id">
            <tr
              :class="{ 'pending-row': batch.status === 'pending_equalization' }"
            >
              <td>
                <strong>{{ batch.batch_no }}</strong>
                <span v-if="batch.needs_equalization && batch.status === 'pending_equalization'" class="status-badge status-pending" style="margin-left: 8px; font-size: 11px;">待匀叶</span>
                <span
                  v-if="getBatchConditions(batch)"
                  :class="['status-badge', getWarningLevelClass(getBatchConditions(batch).warningLevel)]"
                  style="margin-left: 8px; font-size: 11px;"
                >
                  {{ getWarningLevelText(getBatchConditions(batch).warningLevel) }} ({{ getBatchConditions(batch).satisfiedCount }}/3)
                </span>
              </td>
              <td>{{ batch.tea_variety }}</td>
              <td>{{ batch.fresh_leaf_weight }}</td>
              <td>{{ batch.target_withering_hours }}</td>
              <td>
                <span :class="{ 'text-danger': batch.is_target_reached }">{{ batch.withering_hours }}</span>
              </td>
              <td>
                <span
                  :class="{
                    'text-danger': batch.moisture_diff > (thresholds?.moisture_diff_threshold || 7),
                    'text-success': batch.moisture_diff !== null && batch.moisture_diff <= (thresholds?.moisture_diff_threshold || 7)
                  }"
                >
                  {{ batch.moisture_diff !== null ? batch.moisture_diff : '-' }}
                </span>
              </td>
              <td>
                <span
                  :class="{
                    'text-danger': batch.last_curl !== null && batch.last_curl < (thresholds?.curl_percentage_threshold || 58),
                    'text-success': batch.last_curl !== null && batch.last_curl >= (thresholds?.curl_percentage_threshold || 58)
                  }"
                >
                  {{ batch.last_curl !== null ? batch.last_curl : '-' }}
                </span>
              </td>
              <td>
                <span :class="['status-badge', getStatusClass(batch.status)]">
                  {{ getStatusLabel(batch.status) }}
                </span>
              </td>
              <td>
                <router-link :to="`/batch/${batch.id}`" class="btn btn-outline" style="padding: 4px 12px; font-size: 13px;">
                  详情
                </router-link>
              </td>
            </tr>
            <tr v-if="getBatchConditions(batch)" class="conditions-row">
              <td colspan="9" class="conditions-cell">
                <div class="conditions-container">
                  <div
                    v-for="cond in getBatchConditions(batch).details"
                    :key="cond.key"
                    class="condition-item"
                    :class="{ satisfied: cond.satisfied }"
                  >
                    <span class="condition-icon">{{ cond.satisfied ? '✓' : '○' }}</span>
                    <span class="condition-label">{{ cond.label }}</span>
                    <span class="condition-value">{{ cond.value }}</span>
                  </div>
                </div>
              </td>
            </tr>
          </template>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch, defineEmits } from 'vue'
import { getBatches } from '../api'
import { fetchThresholds, checkThreeConditions, getWarningLevelText, getWarningLevelClass } from '../utils/equalizationCheck'

const emit = defineEmits(['update-pending'])

const batches = ref([])
const loading = ref(true)
const currentStatus = ref('')
const thresholds = ref(null)

const getBatchConditions = (batch) => {
  if (batch.status !== 'withering' || !thresholds.value) {
    return null
  }
  return checkThreeConditions(batch, batch.curl_records, thresholds.value)
}

const statusTabs = computed(() => {
  const counts = {
    withering: 0,
    pending_equalization: 0,
    ready_for_rolling: 0,
    rolling: 0
  }
  batches.value.forEach(b => {
    if (counts[b.status] !== undefined) counts[b.status]++
  })
  return [
    { label: '全部', value: '', count: batches.value.length },
    { label: '萎凋中', value: 'withering', count: counts.withering },
    { label: '待匀叶', value: 'pending_equalization', count: counts.pending_equalization },
    { label: '待揉捻', value: 'ready_for_rolling', count: counts.ready_for_rolling },
    { label: '揉捻中', value: 'rolling', count: counts.rolling }
  ]
})

const getStatusLabel = (status) => {
  const labels = {
    withering: '萎凋中',
    pending_equalization: '待匀叶',
    ready_for_rolling: '待揉捻',
    rolling: '揉捻中',
    completed: '已完成'
  }
  return labels[status] || status
}

const getStatusClass = (status) => {
  return `status-${status.replace(/_/g, '-').replace('pending-equalization', 'pending').replace('ready-for-rolling', 'ready')}`
}

const fetchBatches = async () => {
  loading.value = true
  try {
    if (!thresholds.value) {
      thresholds.value = await fetchThresholds()
    }
    const params = currentStatus.value ? { status: currentStatus.value } : {}
    const res = await getBatches(params)
    batches.value = res.data
    emit('update-pending')
  } catch (e) {
    console.error('获取批次列表失败', e)
  } finally {
    loading.value = false
  }
}

watch(currentStatus, () => {
  fetchBatches()
})

onMounted(() => {
  fetchBatches()
})
</script>

<style scoped>
.text-danger {
  color: #e74c3c;
  font-weight: 600;
}
.text-success {
  color: #27ae60;
  font-weight: 600;
}
.badge-pending-highlight {
  background: #e74c3c;
  animation: pulse 1.5s infinite;
}
@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.6; }
}
.conditions-row {
  background: #faf7f2;
}
.conditions-cell {
  padding: 0 !important;
  border: none !important;
}
.conditions-container {
  display: flex;
  gap: 24px;
  padding: 12px 20px;
  flex-wrap: wrap;
}
.condition-item {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  color: #999;
}
.condition-item.satisfied {
  color: #e74c3c;
  font-weight: 500;
}
.condition-icon {
  font-size: 14px;
  width: 18px;
  text-align: center;
}
.condition-item.satisfied .condition-icon {
  color: #e74c3c;
}
.condition-value {
  color: #666;
  font-family: monospace;
}
.warning-normal {
  background: #27ae60;
  color: white;
}
.warning-warning {
  background: #f39c12;
  color: white;
}
.warning-pending {
  background: #e74c3c;
  color: white;
  animation: pulse 1.5s infinite;
}
</style>
