import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { getBackendHealth, getDatabaseHealth } from '../api/health.js'
import { normalizeError, RequestError } from '../utils/error.js'

export const useSystemStore = defineStore('system', () => {
  const backendStatus = ref('unknown')
  const databaseStatus = ref('unknown')
  const backendError = ref(null)
  const databaseError = ref(null)
  const lastCheckedAt = ref(null)
  const checking = computed(() =>
    [backendStatus.value, databaseStatus.value].includes('checking'))
  let backendProbe
  let databaseProbe
  let refresh

  async function check(status, problem, getHealth, isHealthy) {
    status.value = 'checking'
    problem.value = null
    try {
      if (!isHealthy(await getHealth())) {
        throw new RequestError('健康检查返回了无法识别的状态。', { code: 'INVALID_HEALTH' })
      }
      status.value = 'healthy'
    } catch (error) {
      const detail = normalizeError(error)
      status.value = detail.kind === 'offline' ? 'offline' : 'unavailable'
      problem.value = { message: detail.message, code: detail.code, status: detail.status }
    }
  }

  function checkBackend() {
    backendProbe ??= check(backendStatus, backendError, getBackendHealth,
      (data) => data?.status === 'healthy' && typeof data.service === 'string')
      .finally(() => { backendProbe = undefined })
    return backendProbe
  }

  function checkDatabase() {
    databaseProbe ??= check(databaseStatus, databaseError, getDatabaseHealth,
      (data) => data?.status === 'healthy' && data.database === 'SQLite' && data.connected === true)
      .finally(() => { databaseProbe = undefined })
    return databaseProbe
  }

  function refreshSystemStatus() {
    refresh ??= Promise.all([checkBackend(), checkDatabase()])
      .then(() => { lastCheckedAt.value = new Date().toISOString() })
      .finally(() => { refresh = undefined })
    return refresh
  }

  return { backendStatus, databaseStatus, checking, lastCheckedAt, backendError, databaseError,
    checkBackend, checkDatabase, refreshSystemStatus }
})
