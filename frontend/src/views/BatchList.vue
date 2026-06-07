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
          <tr
            v-for="batch in batches"
            :key="batch.id"
            :class="{ 'pending-row': batch.status === 'pending_equalization' }"
          >
            <td>
              <strong>{{ batch.batch_no }}</strong>
              <span v-if="batch.needs_equalization && batch.status === 'pending_equalization'" class="status-badge status-pending" style="margin-left: 8px; font-size: 11px;">待匀叶</span>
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
                  'text-danger': batch.moisture_diff > 7,
                  'text-success': batch.moisture_diff !== null && batch.moisture_diff <= 7
                }"
              >
                {{ batch.moisture_diff !== null ? batch.moisture_diff : '-' }}
              </span>
            </td>
            <td>
              <span
                :class="{
                  'text-danger': batch.last_curl !== null && batch.last_curl < 58,
                  'text-success': batch.last_curl !== null && batch.last_curl >= 58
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
        </tbody>
      </table>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch, defineEmits } from 'vue'
import { getBatches } from '../api'

const emit = defineEmits(['update-pending'])

const batches = ref([])
const loading = ref(true)
const currentStatus = ref('')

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
</style>
