import { getThresholds } from '../api'

let thresholdsCache = null

export const fetchThresholds = async () => {
  if (thresholdsCache) return thresholdsCache
  try {
    const res = await getThresholds()
    thresholdsCache = res.data
    return thresholdsCache
  } catch (e) {
    console.error('获取阈值配置失败', e)
    return {
      moisture_diff_threshold: 7.0,
      curl_percentage_threshold: 58.0,
      curl_consecutive_count: 2
    }
  }
}

export const getThresholdsSync = () => thresholdsCache || {
  moisture_diff_threshold: 7.0,
  curl_percentage_threshold: 58.0,
  curl_consecutive_count: 2
}

export const getLastCurlPercentages = (curlRecords, count) => {
  if (!curlRecords || curlRecords.length === 0) return []
  const sorted = [...curlRecords].sort((a, b) => 
    new Date(b.record_time) - new Date(a.record_time)
  )
  return sorted.slice(0, count).map(r => r.curl_percentage)
}

export const checkThreeConditions = (batch, curlRecords, thresholds) => {
  const t = thresholds || getThresholdsSync()
  
  const condition1 = batch.is_target_reached === true || 
    (batch.withering_hours !== null && batch.withering_hours !== undefined && 
     batch.withering_hours >= batch.target_withering_hours)
  
  const condition2 = batch.moisture_diff !== null && batch.moisture_diff !== undefined && 
    batch.moisture_diff > t.moisture_diff_threshold
  
  const lastCurls = getLastCurlPercentages(curlRecords || batch.curl_records, t.curl_consecutive_count)
  const condition3 = lastCurls.length >= t.curl_consecutive_count && 
    lastCurls.every(c => c < t.curl_percentage_threshold)
  
  const satisfiedCount = [condition1, condition2, condition3].filter(Boolean).length
  
  let warningLevel = 'normal'
  if (satisfiedCount === 3) warningLevel = 'pending'
  else if (satisfiedCount >= 1) warningLevel = 'warning'
  
  const details = [
    { key: 'duration', label: '已达目标萎凋时长', satisfied: condition1, value: `${batch.withering_hours || 0}h / ${batch.target_withering_hours}h` },
    { key: 'moisture', label: `最新含水率差 > ${t.moisture_diff_threshold}%`, satisfied: condition2, value: `${batch.moisture_diff !== null && batch.moisture_diff !== undefined ? batch.moisture_diff : '-'}%` },
    { key: 'curl', label: `连续 ${t.curl_consecutive_count} 次卷曲度 < ${t.curl_percentage_threshold}%`, satisfied: condition3, value: lastCurls.length > 0 ? `[${lastCurls.join(', ')}]%` : '-' }
  ]
  
  return {
    condition1,
    condition2,
    condition3,
    satisfiedCount,
    warningLevel,
    details,
    needsEqualization: satisfiedCount === 3
  }
}

export const buildTriggerReason = (batch, curlRecords, thresholds) => {
  const t = thresholds || getThresholdsSync()
  const check = checkThreeConditions(batch, curlRecords, t)
  
  if (check.needsEqualization) {
    const lastCurls = getLastCurlPercentages(curlRecords || batch.curl_records, t.curl_consecutive_count)
    return `已达目标萎凋时长，含水率差 ${batch.moisture_diff}% 超过阈值（${t.moisture_diff_threshold}%），且连续 ${t.curl_consecutive_count} 次叶缘卷曲度 [${lastCurls.join(', ')}]% 均低于 ${t.curl_percentage_threshold}%`
  }
  return ''
}

export const shouldShowConditionChanged = (batch, curlRecords, thresholds) => {
  const t = thresholds || getThresholdsSync()
  
  if (!batch.equalization) return false
  if (batch.equalization.trigger_reason && batch.equalization.trigger_reason.includes('条件已变化')) return true
  
  const check = checkThreeConditions(batch, curlRecords, t)
  
  if (batch.status === 'pending_equalization' && !check.needsEqualization && batch.is_target_reached) {
    return true
  }
  
  return false
}

export const getWarningLevelText = (level) => {
  const map = {
    normal: '正常',
    warning: '预警',
    pending: '待匀叶'
  }
  return map[level] || level
}

export const getWarningLevelClass = (level) => {
  return `warning-${level}`
}
