import axios from 'axios'

const API_BASE = '/api'

const api = axios.create({
  baseURL: API_BASE,
  timeout: 10000
})

export const getBatches = (params = {}) => api.get('/batches', { params })
export const getBatch = (id) => api.get(`/batches/${id}`)
export const createBatch = (data) => api.post('/batches', data)
export const addMoistureRecord = (batchId, data) => api.post(`/batches/${batchId}/moisture`, data)
export const getMoistureRecords = (batchId) => api.get(`/batches/${batchId}/moisture`)
export const addCurlRecord = (batchId, data) => api.post(`/batches/${batchId}/curl`, data)
export const getCurlRecords = (batchId) => api.get(`/batches/${batchId}/curl`)
export const getBatchStatus = (batchId) => api.get(`/batches/${batchId}/status-check`)
export const getPendingEqualizations = () => api.get('/equalization/pending')
export const confirmEqualization = (batchId, data) => api.post(`/equalization/${batchId}/confirm`, data)
export const startRolling = (batchId) => api.post(`/batches/${batchId}/start-rolling`)
export const getThresholds = () => api.get('/config/thresholds')

export default api
