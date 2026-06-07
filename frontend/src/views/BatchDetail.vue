<template>
  <div>
    <router-link to="/" class="back-link">← 返回批次列表</router-link>

    <div v-if="loading" class="loading">加载中...</div>

    <div v-else-if="!batch" class="empty-state">
      <div class="empty-state-icon">❓</div>
      <p>批次不存在</p>
    </div>

    <div v-else>
      <div class="card" v-if="threeConditions && batch.status !== 'rolling' && batch.status !== 'completed'">
        <div class="three-conditions-header">
          <h3 class="three-conditions-title">待匀叶三条件进度</h3>
          <span
            :class="['status-badge', getWarningLevelClass(threeConditions.warningLevel)]"
            style="font-size: 14px; padding: 6px 14px;"
          >
            {{ getWarningLevelText(threeConditions.warningLevel) }} ({{ threeConditions.satisfiedCount }}/3)
          </span>
        </div>
        <div class="three-conditions-grid">
          <div
            v-for="cond in threeConditions.details"
            :key="cond.key"
            class="condition-card"
            :class="{ satisfied: cond.satisfied }"
          >
            <div class="condition-card-icon">{{ cond.satisfied ? '✓' : '○' }}</div>
            <div class="condition-card-content">
              <div class="condition-card-label">{{ cond.label }}</div>
              <div class="condition-card-value">{{ cond.value }}</div>
            </div>
          </div>
        </div>
      </div>

      <div class="card" v-if="batch.status === 'pending_equalization'">
        <div class="alert" :class="showConditionChanged ? 'alert-info' : 'alert-danger'" style="margin-bottom: 0;">
          <strong v-if="!showConditionChanged">⚠️ 该批次需要匀叶处理</strong>
          <strong v-else>📋 待匀叶条件已变化</strong>
          <br>
          <p style="margin-top: 8px; font-size: 14px;">
            {{ batch.equalization?.trigger_reason || '触发条件已满足，需匀叶员确认后方可进入揉捻' }}
          </p>
          <div v-if="showConditionChanged" style="margin-top: 8px; font-size: 13px; color: #666;">
            <p>条件已变化可正常放行，但仍需人工确认。匀叶员可根据实际情况决定：</p>
            <ul style="margin-left: 20px; margin-top: 4px;">
              <li>是否需要重新翻拌</li>
              <li>或直接确认放行</li>
            </ul>
          </div>
          <button
            v-if="!batch.equalization?.is_confirmed"
            class="btn"
            :class="showConditionChanged ? 'btn-info' : 'btn-danger'"
            style="margin-top: 12px;"
            @click="goToEqualization"
          >
            前往匀叶确认
          </button>
        </div>
      </div>

      <div class="card" v-else-if="batch.status === 'ready_for_rolling'">
        <div class="alert alert-success" style="margin-bottom: 0;">
          <strong>✅ 批次已就绪</strong><br>
          <p style="margin-top: 8px; font-size: 14px;">匀叶已确认，可以开始揉捻</p>
          <button
            class="btn btn-success"
            style="margin-top: 12px;"
            @click="handleStartRolling"
            :disabled="startingRolling"
          >
            {{ startingRolling ? '登记中...' : '登记揉捻开工' }}
          </button>
        </div>
      </div>

      <div class="card" v-else-if="batch.status === 'rolling'">
        <div class="alert alert-info" style="margin-bottom: 0;">
          <strong>🔄 揉捻进行中</strong>
        </div>
      </div>

      <div class="card">
        <h2 class="card-title">批次信息 - {{ batch.batch_no }}</h2>

        <div class="metric-grid">
          <div class="metric-card">
            <div class="metric-value">{{ batch.tea_variety }}</div>
            <div class="metric-label">茶树品种</div>
          </div>
          <div class="metric-card">
            <div class="metric-value">{{ batch.fresh_leaf_weight }} kg</div>
            <div class="metric-label">鲜叶重量</div>
          </div>
          <div class="metric-card">
            <div class="metric-value">{{ batch.target_withering_hours }} h</div>
            <div class="metric-label">目标萎凋时长</div>
          </div>
          <div class="metric-card" :class="{ warning: batch.is_target_reached }">
            <div class="metric-value">{{ batch.withering_hours }} h</div>
            <div class="metric-label">已萎凋时长</div>
          </div>
          <div class="metric-card" :class="getMoistureDiffClass(batch.moisture_diff)">
            <div class="metric-value">{{ batch.moisture_diff !== null ? batch.moisture_diff + '%' : '-' }}</div>
            <div class="metric-label">最新含水率差</div>
          </div>
          <div class="metric-card" :class="getCurlClass(batch.last_curl)">
            <div class="metric-value">{{ batch.last_curl !== null ? batch.last_curl + '%' : '-' }}</div>
            <div class="metric-label">最新卷曲度</div>
          </div>
        </div>

        <div class="detail-grid">
          <div class="detail-item">
            <span class="detail-label">萎凋开始时间：</span>
            <span class="detail-value">{{ formatDateTime(batch.withering_start_time) }}</span>
          </div>
          <div class="detail-item">
            <span class="detail-label">当前状态：</span>
            <span :class="['status-badge', getStatusClass(batch.status)]">{{ getStatusLabel(batch.status) }}</span>
          </div>
          <div class="detail-item" v-if="batch.remarks">
            <span class="detail-label">备注：</span>
            <span class="detail-value">{{ batch.remarks }}</span>
          </div>
          <div class="detail-item">
            <span class="detail-label">是否达标可揉捻：</span>
            <span :class="['status-badge', statusCheck.can_start_rolling ? 'status-ready' : 'status-pending']">
              {{ statusCheck.can_start_rolling ? '是' : '否' }}
            </span>
          </div>
          <div class="detail-item" v-if="statusCheck.reason">
            <span class="detail-label">判定说明：</span>
            <span class="detail-value">{{ statusCheck.reason }}</span>
          </div>
        </div>
      </div>

      <div class="card">
        <h2 class="card-title">
          上下层含水率趋势
          <button class="btn btn-secondary" style="float: right; padding: 4px 12px; font-size: 13px;" @click="showMoistureModal = true">
            + 记录含水率
          </button>
        </h2>

        <div v-if="moistureRecords.length === 0" class="empty-state" style="padding: 40px 20px;">
          <div class="empty-state-icon">📊</div>
          <p>暂无含水率记录</p>
        </div>
        <div v-else class="chart-container" ref="moistureChartRef"></div>
      </div>

      <div class="card">
        <h2 class="card-title">
          叶缘卷曲度抽检记录
          <button class="btn btn-secondary" style="float: right; padding: 4px 12px; font-size: 13px;" @click="showCurlModal = true">
            + 抽检卷曲度
          </button>
        </h2>

        <div v-if="curlRecords.length === 0" class="empty-state" style="padding: 40px 20px;">
          <div class="empty-state-icon">📋</div>
          <p>暂无卷曲度抽检记录</p>
        </div>
        <table v-else>
          <thead>
            <tr>
              <th>序号</th>
              <th>检测时间</th>
              <th>叶缘卷曲度(%)</th>
              <th>是否达标(≥58%)</th>
              <th>抽检人</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(record, index) in curlRecords.slice().reverse()" :key="record.id">
              <td>{{ curlRecords.length - index }}</td>
              <td>{{ formatDateTime(record.record_time) }}</td>
              <td>
                <span :class="record.curl_percentage >= 58 ? 'text-success' : 'text-danger'" style="font-weight: 600;">
                  {{ record.curl_percentage }}%
                </span>
              </td>
              <td>
                <span v-if="record.curl_percentage >= 58" class="status-badge status-ready">达标</span>
                <span v-else class="status-badge status-pending">未达标</span>
              </td>
              <td>{{ record.sampled_by || '-' }}</td>
            </tr>
          </tbody>
        </table>
      </div>

      <div class="card" v-if="batch.equalization">
        <h2 class="card-title">匀叶处理记录</h2>
        <div class="detail-grid">
          <div class="detail-item">
            <span class="detail-label">触发时间：</span>
            <span class="detail-value">{{ formatDateTime(batch.equalization.triggered_at) }}</span>
          </div>
          <div class="detail-item">
            <span class="detail-label">触发原因：</span>
            <span class="detail-value">{{ batch.equalization.trigger_reason }}</span>
          </div>
          <div class="detail-item">
            <span class="detail-label">确认状态：</span>
            <span :class="['status-badge', batch.equalization.is_confirmed ? 'status-ready' : 'status-pending']">
              {{ batch.equalization.is_confirmed ? '已确认' : '待确认' }}
            </span>
          </div>
          <div class="detail-item" v-if="batch.equalization.is_confirmed">
            <span class="detail-label">确认人：</span>
            <span class="detail-value">{{ batch.equalization.confirmed_by }}</span>
          </div>
          <div class="detail-item" v-if="batch.equalization.is_confirmed">
            <span class="detail-label">确认时间：</span>
            <span class="detail-value">{{ formatDateTime(batch.equalization.confirmed_at) }}</span>
          </div>
          <div class="detail-item" v-if="batch.equalization.notes">
            <span class="detail-label">处理备注：</span>
            <span class="detail-value">{{ batch.equalization.notes }}</span>
          </div>
        </div>
      </div>
    </div>

    <div v-if="showMoistureModal" class="modal-mask" @click.self="showMoistureModal = false">
      <div class="modal">
        <h3 class="modal-title">记录含水率</h3>
        <div class="form-row">
          <div class="form-group">
            <label class="form-label">上层含水率 (%)</label>
            <input type="number" step="0.1" min="0" max="100" class="form-input" v-model.number="moistureForm.upper_moisture" placeholder="如: 62.5">
          </div>
          <div class="form-group">
            <label class="form-label">下层含水率 (%)</label>
            <input type="number" step="0.1" min="0" max="100" class="form-input" v-model.number="moistureForm.lower_moisture" placeholder="如: 58.3">
          </div>
        </div>
        <div class="form-group">
          <label class="form-label">记录人</label>
          <input type="text" class="form-input" v-model="moistureForm.recorded_by" placeholder="如: 李师傅">
        </div>
        <div class="modal-footer">
          <button class="btn btn-outline" @click="showMoistureModal = false">取消</button>
          <button class="btn btn-primary" @click="submitMoisture" :disabled="submittingMoisture">
            {{ submittingMoisture ? '提交中...' : '提交' }}
          </button>
        </div>
      </div>
    </div>

    <div v-if="showCurlModal" class="modal-mask" @click.self="showCurlModal = false">
      <div class="modal">
        <h3 class="modal-title">抽检叶缘卷曲度</h3>
        <div class="alert alert-info" style="font-size: 13px;">
          揉捻前抽检上报叶缘卷曲度百分比。连续2次低于58%且含水率差超过7%时，批次将进入待匀叶状态。
        </div>
        <div class="form-group">
          <label class="form-label">叶缘卷曲度 (%)</label>
          <input type="number" step="0.1" min="0" max="100" class="form-input" v-model.number="curlForm.curl_percentage" placeholder="如: 60.5">
        </div>
        <div class="form-group">
          <label class="form-label">抽检人</label>
          <input type="text" class="form-input" v-model="curlForm.sampled_by" placeholder="如: 王检验员">
        </div>
        <div class="modal-footer">
          <button class="btn btn-outline" @click="showCurlModal = false">取消</button>
          <button class="btn btn-primary" @click="submitCurl" :disabled="submittingCurl">
            {{ submittingCurl ? '提交中...' : '提交' }}
          </button>
        </div>
      </div>
    </div>

    <div v-if="showEqualizationAlert" class="modal-mask" @click.self="showEqualizationAlert = false">
      <div class="modal">
        <div class="alert" :class="alertContent.type === 'danger' ? 'alert-danger' : 'alert-info'" style="margin-bottom: 16px;">
          <strong>{{ alertContent.title }}</strong><br>
          <p style="margin-top: 8px; font-size: 14px;">{{ alertContent.reason }}</p>
          <div v-if="alertContent.type === 'info'" style="margin-top: 12px; font-size: 13px; color: #666;">
            <p style="font-weight: 600; color: #333; margin-bottom: 8px;">📋 待匀叶期间再次抽检说明：</p>
            <p>在「待匀叶」状态下，继续记录含水率或抽检卷曲度，系统会重新判定：</p>
            <ul style="margin-top: 8px; margin-left: 20px;">
              <li>若<strong>含水率差降至阈值以内</strong> 或 <strong>连续N次卷曲度达标</strong>，触发原因将自动更新为"条件已变化，可正常放行"</li>
              <li>但批次仍保持「待匀叶」状态，需<strong>匀叶员人工确认</strong>后方可解除</li>
              <li>匀叶员可根据实际情况决定是否需要重新翻拌，或直接确认放行</li>
            </ul>
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn btn-outline" @click="showEqualizationAlert = false">知道了</button>
          <button
            v-if="alertContent.type === 'danger'"
            class="btn btn-danger"
            @click="showEqualizationAlert = false; goToEqualization()"
          >
            前往匀叶确认
          </button>
          <button
            v-else
            class="btn btn-info"
            @click="showEqualizationAlert = false; goToEqualization()"
          >
            前往匀叶确认
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, watch, nextTick, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import * as echarts from 'echarts'
import dayjs from 'dayjs'
import {
  getBatch, getMoistureRecords, getCurlRecords, getBatchStatus,
  addMoistureRecord, addCurlRecord, startRolling
} from '../api'
import {
  fetchThresholds, checkThreeConditions, getWarningLevelText,
  getWarningLevelClass, shouldShowConditionChanged, buildTriggerReason
} from '../utils/equalizationCheck'

const props = defineProps(['id'])
const route = useRoute()
const router = useRouter()

const emit = defineEmits(['update-pending'])

const batchId = computed(() => props.id || route.params.id)

const batch = ref(null)
const moistureRecords = ref([])
const curlRecords = ref([])
const statusCheck = ref({ can_start_rolling: false, reason: '' })
const loading = ref(true)
const moistureChartRef = ref(null)
let moistureChart = null

const showMoistureModal = ref(false)
const showCurlModal = ref(false)
const submittingMoisture = ref(false)
const submittingCurl = ref(false)
const startingRolling = ref(false)
const thresholds = ref(null)
const showEqualizationAlert = ref(false)
const alertContent = ref({ type: '', title: '', reason: '' })

const moistureForm = ref({
  upper_moisture: null,
  lower_moisture: null,
  recorded_by: ''
})

const curlForm = ref({
  curl_percentage: null,
  sampled_by: ''
})

const formatDateTime = (dt) => dayjs(dt).format('YYYY-MM-DD HH:mm')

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

const getMoistureDiffClass = (diff) => {
  if (diff === null) return ''
  const t = thresholds.value?.moisture_diff_threshold || 7
  if (diff > t) return 'danger'
  if (diff > t - 2) return 'warning'
  return ''
}

const getCurlClass = (curl) => {
  if (curl === null) return ''
  const t = thresholds.value?.curl_percentage_threshold || 58
  if (curl < t) return 'danger'
  return ''
}

const threeConditions = computed(() => {
  if (!batch.value || !thresholds.value) return null
  return checkThreeConditions(batch.value, curlRecords.value, thresholds.value)
})

const showConditionChanged = computed(() => {
  if (!batch.value || !thresholds.value) return false
  return shouldShowConditionChanged(batch.value, curlRecords.value, thresholds.value)
})

const renderMoistureChart = () => {
  if (moistureRecords.value.length === 0) return

  if (moistureChart) moistureChart.dispose()

  let chartEl = moistureChartRef.value
  if (!chartEl) {
    chartEl = document.querySelector('.chart-container')
  }
  if (!chartEl) return

  if (chartEl.clientHeight === 0) {
    chartEl.style.height = '380px'
  }

  moistureChart = echarts.init(chartEl)

  const times = moistureRecords.value.map(r => formatDateTime(r.record_time))
  const upperData = moistureRecords.value.map(r => r.upper_moisture)
  const lowerData = moistureRecords.value.map(r => r.lower_moisture)
  const diffData = moistureRecords.value.map(r => +(Math.abs(r.upper_moisture - r.lower_moisture)).toFixed(1))

  const option = {
    tooltip: {
      trigger: 'axis',
      formatter: (params) => {
        let html = `<div style="font-weight: 600; margin-bottom: 4px;">${params[0].axisValue}</div>`
        params.forEach(p => {
          html += `<div>${p.marker} ${p.seriesName}: <strong>${p.value}%</strong></div>`
        })
        return html
      }
    },
    legend: {
      data: ['上层含水率', '下层含水率', '含水率差'],
      top: 0
    },
    grid: {
      left: '3%',
      right: '4%',
      bottom: '3%',
      top: '15%',
      containLabel: true
    },
    xAxis: {
      type: 'category',
      boundaryGap: false,
      data: times,
      axisLabel: { rotate: 30, fontSize: 11 }
    },
    yAxis: [
      {
        type: 'value',
        name: '含水率 (%)',
        min: 0,
        max: 100,
        axisLabel: { formatter: '{value}%' }
      },
      {
        type: 'value',
        name: '差值 (%)',
        min: 0,
        max: 20,
        position: 'right',
        axisLabel: { formatter: '{value}%' }
      }
    ],
    series: [
      {
        name: '上层含水率',
        type: 'line',
        smooth: true,
        symbol: 'circle',
        symbolSize: 8,
        lineStyle: { width: 3, color: '#CD853F' },
        itemStyle: { color: '#CD853F' },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(205, 133, 63, 0.3)' },
            { offset: 1, color: 'rgba(205, 133, 63, 0.05)' }
          ])
        },
        data: upperData
      },
      {
        name: '下层含水率',
        type: 'line',
        smooth: true,
        symbol: 'circle',
        symbolSize: 8,
        lineStyle: { width: 3, color: '#8B4513' },
        itemStyle: { color: '#8B4513' },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(139, 69, 19, 0.3)' },
            { offset: 1, color: 'rgba(139, 69, 19, 0.05)' }
          ])
        },
        data: lowerData
      },
      {
        name: '含水率差',
        type: 'line',
        yAxisIndex: 1,
        smooth: true,
        symbol: 'diamond',
        symbolSize: 8,
        lineStyle: { width: 2, type: 'dashed', color: '#e74c3c' },
        itemStyle: { color: '#e74c3c' },
        data: diffData,
        markLine: {
          silent: true,
          symbol: 'none',
          lineStyle: { color: '#e74c3c', type: 'solid', width: 1 },
          label: { formatter: '阈值 7%', color: '#e74c3c', fontSize: 11 },
          data: [{ yAxis: 7 }]
        }
      }
    ]
  }

  moistureChart.setOption(option)
}

let prevBatchStatus = null
let prevTriggerReason = null

const fetchAllData = async () => {
  loading.value = true
  try {
    if (!thresholds.value) {
      thresholds.value = await fetchThresholds()
    }
    const [batchRes, moistureRes, curlRes, statusRes] = await Promise.all([
      getBatch(batchId.value),
      getMoistureRecords(batchId.value),
      getCurlRecords(batchId.value),
      getBatchStatus(batchId.value)
    ])
    batch.value = batchRes.data
    moistureRecords.value = moistureRes.data
    curlRecords.value = curlRes.data
    statusCheck.value = statusRes.data

    nextTick(() => {
      setTimeout(() => {
        renderMoistureChart()
      }, 100)
    })
  } catch (e) {
    console.error('获取批次详情失败', e)
  } finally {
    loading.value = false
  }
}

const checkStatusChange = () => {
  if (!batch.value || !thresholds.value) return

  const newStatus = batch.value.status
  const newReason = batch.value.equalization?.trigger_reason || null
  const newCheck = checkThreeConditions(batch.value, curlRecords.value, thresholds.value)

  let alertType = null

  if (prevBatchStatus !== 'pending_equalization' && newStatus === 'pending_equalization') {
    alertType = 'new_pending'
  } else if (prevBatchStatus === 'pending_equalization' && newStatus === 'pending_equalization') {
    if (prevTriggerReason !== newReason && newCheck.satisfiedCount < 3) {
      alertType = 'condition_changed'
    }
  } else if (prevBatchStatus === 'pending_equalization' && newStatus === 'ready_for_rolling') {
    if (newCheck.satisfiedCount < 3) {
      alertType = 'condition_changed'
    }
  }

  if (alertType) {
    let reasonText = ''
    if (alertType === 'new_pending') {
      reasonText = newReason || buildTriggerReason(batch.value, curlRecords.value, thresholds.value)
      alertContent.value = {
        type: 'danger',
        title: '⚠️ 批次已进入待匀叶状态',
        reason: reasonText
      }
    } else if (alertType === 'condition_changed') {
      reasonText = batch.value.equalization?.trigger_reason || 
        '条件已变化，可正常放行，但仍需人工确认'
      alertContent.value = {
        type: 'info',
        title: '📋 待匀叶条件已变化',
        reason: reasonText
      }
    }
    showEqualizationAlert.value = true
  }

  prevBatchStatus = newStatus
  prevTriggerReason = newReason
}

const submitMoisture = async () => {
  if (moistureForm.value.upper_moisture === null || moistureForm.value.lower_moisture === null) {
    alert('请填写完整的含水率数据')
    return
  }
  submittingMoisture.value = true
  try {
    prevBatchStatus = batch.value?.status
    prevTriggerReason = batch.value?.equalization?.trigger_reason || null
    
    await addMoistureRecord(batchId.value, moistureForm.value)
    showMoistureModal.value = false
    moistureForm.value = { upper_moisture: null, lower_moisture: null, recorded_by: '' }
    await fetchAllData()
    checkStatusChange()
    emit('update-pending')
  } catch (e) {
    alert(e.response?.data?.detail || '提交失败')
  } finally {
    submittingMoisture.value = false
  }
}

const submitCurl = async () => {
  if (curlForm.value.curl_percentage === null) {
    alert('请填写卷曲度数据')
    return
  }
  submittingCurl.value = true
  try {
    prevBatchStatus = batch.value?.status
    prevTriggerReason = batch.value?.equalization?.trigger_reason || null
    
    await addCurlRecord(batchId.value, curlForm.value)
    showCurlModal.value = false
    curlForm.value = { curl_percentage: null, sampled_by: '' }
    await fetchAllData()
    checkStatusChange()
    emit('update-pending')
  } catch (e) {
    alert(e.response?.data?.detail || '提交失败')
  } finally {
    submittingCurl.value = false
  }
}

const handleStartRolling = async () => {
  if (!confirm('确认登记该批次开始揉捻？')) return
  startingRolling.value = true
  try {
    await startRolling(batchId.value)
    await fetchAllData()
  } catch (e) {
    alert(e.response?.data?.detail || '登记失败')
  } finally {
    startingRolling.value = false
  }
}

const goToEqualization = () => {
  router.push('/equalization')
}

watch(batchId, () => {
  if (batchId.value) fetchAllData()
})

watch(moistureRecords, () => {
  if (moistureRecords.value.length > 0) {
    nextTick(() => {
      setTimeout(() => {
        renderMoistureChart()
      }, 200)
    })
  }
}, { deep: true })

onMounted(() => {
  fetchAllData()

  window.addEventListener('resize', () => {
    if (moistureChart) moistureChart.resize()
  })
})
</script>

<style scoped>
.detail-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
  gap: 12px;
}
.detail-item {
  display: flex;
  padding: 10px 0;
  border-bottom: 1px solid #f5f0e8;
}
.detail-label {
  color: #888;
  min-width: 120px;
}
.detail-value {
  flex: 1;
  color: #333;
}
.text-success { color: #27ae60; }
.text-danger { color: #e74c3c; }

.three-conditions-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}
.three-conditions-title {
  font-size: 16px;
  color: #8B4513;
  margin: 0;
}
.three-conditions-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: 12px;
}
.condition-card {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px;
  background: #faf7f2;
  border: 2px solid #e8e0d5;
  border-radius: 8px;
  transition: all 0.3s;
}
.condition-card.satisfied {
  background: #fef5f5;
  border-color: #f5c6cb;
}
.condition-card-icon {
  width: 32px;
  height: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #e8e0d5;
  color: #999;
  border-radius: 50%;
  font-weight: 700;
  font-size: 16px;
  flex-shrink: 0;
}
.condition-card.satisfied .condition-card-icon {
  background: #e74c3c;
  color: white;
}
.condition-card-content {
  flex: 1;
  min-width: 0;
}
.condition-card-label {
  font-size: 13px;
  color: #666;
  margin-bottom: 4px;
}
.condition-card.satisfied .condition-card-label {
  color: #e74c3c;
  font-weight: 600;
}
.condition-card-value {
  font-size: 15px;
  font-weight: 600;
  color: #333;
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
@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.6; }
}
.btn-info {
  background: #3498db;
  color: white;
  border: none;
}
.btn-info:hover {
  background: #2980b9;
}
</style>
