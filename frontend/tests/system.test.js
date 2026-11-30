import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, expect, it, vi } from 'vitest'
import { getBackendHealth, getDatabaseHealth } from '../src/api/health.js'
import { useAppStore } from '../src/stores/app.js'
import { useSystemStore } from '../src/stores/system.js'
import { RequestError } from '../src/utils/error.js'

vi.mock('../src/api/health.js', () => ({ getBackendHealth: vi.fn(), getDatabaseHealth: vi.fn() }))

beforeEach(() => {
  setActivePinia(createPinia())
  vi.resetAllMocks()
  getBackendHealth.mockResolvedValue({ status: 'healthy', service: 'AgentGuard Backend' })
  getDatabaseHealth.mockResolvedValue({ status: 'healthy', database: 'SQLite', connected: true })
})

it('维护应用信息及侧栏折叠状态', () => {
  const app = useAppStore()
  expect(app).toMatchObject({ appName: 'AgentGuard', appVersion: '1.0.0', sidebarCollapsed: false })
  app.toggleSidebar()
  expect(app.sidebarCollapsed).toBe(true)
  app.setSidebarCollapsed(false)
  expect(app.sidebarCollapsed).toBe(false)
})

it('在加载、成功之间切换，并合并重叠请求', async () => {
  const system = useSystemStore()
  expect(system.backendStatus).toBe('unknown')
  const first = system.refreshSystemStatus()
  expect(system).toMatchObject({ backendStatus: 'checking', databaseStatus: 'checking', checking: true })
  await Promise.all([first, system.refreshSystemStatus(), system.checkBackend()])
  expect(getBackendHealth).toHaveBeenCalledTimes(1)
  expect(getDatabaseHealth).toHaveBeenCalledTimes(1)
  expect(system).toMatchObject({ backendStatus: 'healthy', databaseStatus: 'healthy', checking: false })
  expect(Date.parse(system.lastCheckedAt)).not.toBeNaN()
})

it('独立呈现 SQLite 503 并在恢复时清空错误', async () => {
  const system = useSystemStore()
  getDatabaseHealth.mockRejectedValueOnce(new RequestError('数据库暂时不可用', {
    kind: 'http', status: 503, code: 'DATABASE_UNAVAILABLE',
  }))
  await system.refreshSystemStatus()
  expect(system).toMatchObject({
    backendStatus: 'healthy', databaseStatus: 'unavailable',
    databaseError: { status: 503, code: 'DATABASE_UNAVAILABLE' },
  })
  await system.refreshSystemStatus()
  expect(system.databaseStatus).toBe('healthy')
  expect(system.databaseError).toBeNull()
})

it('后端断开后清除旧的健康状态', async () => {
  const system = useSystemStore()
  await system.refreshSystemStatus()
  const offline = new RequestError('无法连接后端服务', { kind: 'offline' })
  getBackendHealth.mockRejectedValueOnce(offline)
  getDatabaseHealth.mockRejectedValueOnce(offline)
  await system.refreshSystemStatus()
  expect(system).toMatchObject({ backendStatus: 'offline', databaseStatus: 'offline' })
})

it('不把错误格式的成功响应判为健康', async () => {
  const system = useSystemStore()
  getDatabaseHealth.mockResolvedValueOnce({ status: 'healthy', connected: false })
  await system.refreshSystemStatus()
  expect(system.databaseError.code).toBe('INVALID_HEALTH')
})
