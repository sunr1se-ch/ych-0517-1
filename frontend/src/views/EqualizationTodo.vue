<template>
  <div>
    <router-link to="/" class="back-link">← 返回批次列表</router-link>

    <div class="card">
      <h2 class="card-title">匀叶待办与确认</h2>

      <div v-if="loading" class="loading">加载中...</div>

      <div v-else-if="pendingBatches.length === 0" class="empty-state">
        <div class="empty-state-icon">✅</div>
        <p>暂无待匀叶的批次</p>
        <p style="font-size: 14px; color: #999; margin-top: 8px;">所有批次状态正常</p>
      </div>

      <div v-else>
        <div class="alert alert-warning">
          <strong>⚠️ 待匀叶提醒</strong><br>
          共 <strong style="color: #e74c3c;">{{ pendingBatches.length }}</strong> 个批次需要匀叶处理。
          匀叶员完成翻拌均匀并确认后，批次方可进入揉捻工序。
        </div>

        <div
          v-for="batch in pendingBatches"
          :key="batch.id"
          class="pending-card"
        >
          <div class="pending-header">
            <div>
              <h3 style="font-size: 18px; color: #8B4513;">{{ batch.batch_no }}</h3>
              <p style="color: #888; font-size: 14px; margin-top: 4px;">
                {{ batch.tea_variety }} · {{ batch.fresh_leaf_weight }} kg
              </p>
            </div>
            <span class="status-badge status-pending" style="font-size: 14px; padding: 6px 14px;">待匀叶</span>
          </div>

          <div class="metric-grid" style="grid-template-columns: repeat(4, 1fr); margin: 16px 0;">
            <div class="metric-card">
              <div class="metric-value">{{ batch.withering_hours }} h</div>
              <div class="metric-label">已萎凋 / 目标 {{ batch.target_withering_hours }}h</div>
            </div>
            <div class="metric-card" :class="{ danger: batch.moisture_diff > (thresholds?.moisture_diff_threshold || 7) }">
              <div class="metric-value">{{ batch.moisture_diff }}%</div>
              <div class="metric-label">含水率差 (阈值 {{ thresholds?.moisture_diff_threshold || 7 }}%)</div>
            </div>
            <div class="metric-card" :class="{ danger: batch.last_curl < (thresholds?.curl_percentage_threshold || 58) }">
              <div class="metric-value">{{ batch.last_curl }}%</div>
              <div class="metric-label">最新卷曲度 (阈值 {{ thresholds?.curl_percentage_threshold || 58 }}%)</div>
            </div>
            <div class="metric-card">
              <div class="metric-value">{{ batch.curl_records?.length || 0 }}</div>
              <div class="metric-label">抽检次数</div>
            </div>
          </div>

          <div :class="['alert', showRecheckInfo(batch) ? 'alert-info' : 'alert-danger']" style="margin-bottom: 16px;">
            <strong>{{ showRecheckInfo(batch) ? '📋 触发原因（已变化）：' : '触发原因：' }}</strong><br>
            {{ batch.equalization?.trigger_reason || '待匀叶条件已满足' }}
          </div>

          <div v-if="showRecheckInfo(batch)" class="alert alert-info" style="margin-bottom: 16px;">
            <strong>📋 待匀叶期间再次抽检说明：</strong><br>
            <p style="margin-top: 8px; font-size: 14px;">
              在「待匀叶」状态下，继续记录含水率或抽检卷曲度，系统会重新判定：
            </p>
            <ul style="margin-top: 8px; margin-left: 20px; font-size: 14px;">
              <li>若<strong>含水率差降至 ≤ {{ thresholds?.moisture_diff_threshold || 7 }}%</strong> 或 <strong>连续{{ thresholds?.curl_consecutive_count || 2 }}次卷曲度 ≥ {{ thresholds?.curl_percentage_threshold || 58 }}%</strong>，触发原因将自动更新为"条件已变化，可正常放行"</li>
              <li>但批次仍保持「待匀叶」状态，需<strong>匀叶员人工确认</strong>后方可解除</li>
              <li>匀叶员可根据实际情况决定是否需要重新翻拌，或直接确认放行</li>
            </ul>
          </div>

          <div class="pending-actions">
            <router-link
              :to="`/batch/${batch.id}`"
              class="btn btn-outline"
              style="padding: 8px 16px;"
            >
              查看详情/追加记录
            </router-link>
            <button
              class="btn btn-success"
              style="padding: 8px 20px;"
              @click="openConfirmModal(batch)"
            >
              ✓ 匀叶完成，确认放行
            </button>
          </div>
        </div>
      </div>
    </div>

    <div v-if="showConfirmModal" class="modal-mask" @click.self="showConfirmModal = false">
      <div class="modal">
        <h3 class="modal-title">确认匀叶完成</h3>

        <div class="alert alert-warning" style="margin-bottom: 16px; font-size: 14px;">
          批次：<strong>{{ selectedBatch?.batch_no }}</strong><br>
          请确认已完成匀叶操作（上下层翻拌均匀），确认后批次将进入「待揉捻」状态。
        </div>

        <div class="form-group">
          <label class="form-label">匀叶员姓名 *</label>
          <input type="text" class="form-input" v-model="confirmForm.confirmed_by" placeholder="请输入姓名">
        </div>

        <div class="form-group">
          <label class="form-label">处理备注</label>
          <textarea
            class="form-input"
            rows="3"
            v-model="confirmForm.notes"
            placeholder="如：已将萎凋架上下层茶叶全部翻拌均匀，静置1小时后含水率差恢复正常..."
          ></textarea>
        </div>

        <div class="modal-footer">
          <button class="btn btn-outline" @click="showConfirmModal = false">取消</button>
          <button class="btn btn-success" @click="submitConfirm" :disabled="submitting">
            {{ submitting ? '确认中...' : '确认放行' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, defineEmits } from 'vue'
import { getPendingEqualizations, confirmEqualization } from '../api'
import { fetchThresholds, shouldShowConditionChanged } from '../utils/equalizationCheck'

const emit = defineEmits(['update-pending'])

const pendingBatches = ref([])
const loading = ref(true)
const showConfirmModal = ref(false)
const selectedBatch = ref(null)
const submitting = ref(false)
const thresholds = ref(null)

const confirmForm = ref({
  confirmed_by: '',
  notes: ''
})

const showRecheckInfo = (batch) => {
  return shouldShowConditionChanged(batch, batch.curl_records, thresholds.value)
}

const fetchPending = async () => {
  loading.value = true
  try {
    if (!thresholds.value) {
      thresholds.value = await fetchThresholds()
    }
    const res = await getPendingEqualizations()
    pendingBatches.value = res.data
    emit('update-pending')
  } catch (e) {
    console.error('获取待匀叶列表失败', e)
  } finally {
    loading.value = false
  }
}

const openConfirmModal = (batch) => {
  selectedBatch.value = batch
  confirmForm.value = { confirmed_by: '', notes: '' }
  showConfirmModal.value = true
}

const submitConfirm = async () => {
  if (!confirmForm.value.confirmed_by.trim()) {
    alert('请输入匀叶员姓名')
    return
  }
  if (!selectedBatch.value) return

  submitting.value = true
  try {
    await confirmEqualization(selectedBatch.value.id, confirmForm.value)
    showConfirmModal.value = false
    await fetchPending()
    alert('确认成功，批次已进入待揉捻状态')
  } catch (e) {
    alert(e.response?.data?.detail || '确认失败')
  } finally {
    submitting.value = false
  }
}

onMounted(() => {
  fetchPending()
})
</script>

<style scoped>
.pending-card {
  background: #fffaf0;
  border: 2px solid #ffeeba;
  border-radius: 10px;
  padding: 20px;
  margin-bottom: 20px;
  transition: all 0.3s;
}
.pending-card:hover {
  box-shadow: 0 4px 16px rgba(255, 193, 7, 0.2);
  border-color: #ffc107;
}
.pending-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-bottom: 16px;
  border-bottom: 1px dashed #ffeeba;
}
.pending-actions {
  display: flex;
  gap: 12px;
  justify-content: flex-end;
  padding-top: 16px;
  border-top: 1px dashed #ffeeba;
}
</style>
