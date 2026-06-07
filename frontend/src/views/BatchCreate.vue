<template>
  <div>
    <router-link to="/" class="back-link">← 返回批次列表</router-link>

    <div class="card">
      <h2 class="card-title">登记新批次鲜叶</h2>

      <div class="form-group">
        <label class="form-label">批次号 *</label>
        <input type="text" class="form-input" v-model="form.batch_no" placeholder="如: DH-2026-001">
      </div>

      <div class="form-row">
        <div class="form-group">
          <label class="form-label">茶树品种 *</label>
          <select class="form-input" v-model="form.tea_variety">
            <option value="">请选择</option>
            <option value="凤庆大叶种">凤庆大叶种</option>
            <option value="勐库大叶种">勐库大叶种</option>
            <option value="勐海大叶种">勐海大叶种</option>
            <option value="其他">其他</option>
          </select>
        </div>
        <div class="form-group">
          <label class="form-label">鲜叶重量 (kg) *</label>
          <input type="number" step="0.1" min="0" class="form-input" v-model.number="form.fresh_leaf_weight" placeholder="如: 250">
        </div>
      </div>

      <div class="form-row">
        <div class="form-group">
          <label class="form-label">目标萎凋时长 (小时) *</label>
          <input type="number" step="0.5" min="0" class="form-input" v-model.number="form.target_withering_hours" placeholder="如: 8">
        </div>
        <div class="form-group">
          <label class="form-label">萎凋开始时间 *</label>
          <input type="datetime-local" class="form-input" v-model="form.withering_start_time">
        </div>
      </div>

      <div class="form-group">
        <label class="form-label">备注</label>
        <textarea class="form-input" rows="3" v-model="form.remarks" placeholder="采摘情况、等级等信息"></textarea>
      </div>

      <div class="alert alert-info" style="margin-top: 20px;">
        <strong>萎凋判定规则：</strong><br>
        已达目标萎凋时长，但上层与下层含水率差超过 7 个百分点，且叶缘卷曲度连续 2 次低于 58%，则该批进入「待匀叶」状态，不得进入揉捻。
      </div>

      <div style="margin-top: 20px; text-align: right;">
        <button class="btn btn-outline" style="margin-right: 10px;" @click="router.back()">取消</button>
        <button class="btn btn-primary" @click="handleSubmit" :disabled="submitting">
          {{ submitting ? '提交中...' : '登记批次' }}
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import dayjs from 'dayjs'
import { createBatch } from '../api'

const router = useRouter()
const submitting = ref(false)

const form = ref({
  batch_no: '',
  tea_variety: '',
  fresh_leaf_weight: null,
  target_withering_hours: null,
  withering_start_time: '',
  remarks: ''
})

onMounted(() => {
  form.value.withering_start_time = dayjs().format('YYYY-MM-DDTHH:mm')
  const now = dayjs()
  const seq = String(now.format('DDHHmm')).slice(-3)
  form.value.batch_no = `DH-${now.format('YYYY')}-${seq}`
})

const handleSubmit = async () => {
  if (!form.value.batch_no || !form.value.tea_variety || !form.value.fresh_leaf_weight ||
      !form.value.target_withering_hours || !form.value.withering_start_time) {
    alert('请填写所有必填项')
    return
  }

  submitting.value = true
  try {
    const submitData = {
      ...form.value,
      withering_start_time: dayjs(form.value.withering_start_time).toISOString()
    }
    const res = await createBatch(submitData)
    router.push(`/batch/${res.data.id}`)
  } catch (e) {
    alert(e.response?.data?.detail || '提交失败')
  } finally {
    submitting.value = false
  }
}
</script>
