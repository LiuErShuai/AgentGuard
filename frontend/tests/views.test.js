// @vitest-environment jsdom
import { createPinia } from 'pinia'
import { afterEach, expect, it, vi } from 'vitest'
import { createApp, nextTick } from 'vue'
import { createMemoryHistory } from 'vue-router'
import { createAppRouter } from '../src/router/index.js'
import { useSystemStore } from '../src/stores/system.js'
import Dashboard from '../src/views/dashboard/Dashboard.vue'

let mounted
vi.mock('../src/api/changes.js', () => ({
  getComparisons: vi.fn().mockResolvedValue({ total: 0, items: [], page: 1, page_size: 3 }),
}))
vi.mock('../src/api/projects.js', () => ({
  getProjectStatistics: vi.fn().mockResolvedValue({
    total: 0, active: 0, empty: 0, missing: 0, invalid: 0, unavailable: 0,
  }),
}))
afterEach(() => { mounted?.unmount(); document.body.replaceChildren(); mounted = undefined })

it('路由处理根地址、占位及 404，并更新页面标题', async () => {
  const router = createAppRouter(createMemoryHistory())
  await router.push('/')
  expect(router.currentRoute.value.path).toBe('/dashboard')
  await router.push('/changes')
  expect(document.title).toBe('代码变更分析 · AgentGuard')
  expect(router.currentRoute.value.meta.description).toBeTruthy()
  await router.push('/projects/12')
  expect(router.currentRoute.value.name).toBe('project-detail')
  expect(router.currentRoute.value.meta.menuPath).toBe('/projects')
  await router.push('/projects/12/commits')
  expect(router.currentRoute.value.name).toBe('commit-history')
  await router.push('/changes/history')
  expect(router.currentRoute.value.name).toBe('change-history')
  await router.push('/changes/12')
  expect(router.currentRoute.value.name).toBe('change-detail')
  await router.push('/unknown/path')
  expect(router.currentRoute.value.meta.title).toBe('页面未找到')
})

it('工作台呈现检测中和数据库错误状态', async () => {
  const pinia = createPinia()
  const system = useSystemStore(pinia)
  system.backendStatus = 'checking'
  system.databaseStatus = 'checking'
  const host = document.body.appendChild(document.createElement('div'))
  const router = createAppRouter(createMemoryHistory())
  await router.push('/dashboard')
  mounted = createApp(Dashboard).use(pinia).use(router)
  for (const name of ['el-tag', 'el-icon', 'el-button']) {
    mounted.component(name, { template: '<span><slot /></span>' })
  }
  mounted.mount(host)
  expect(host.querySelector('[data-probe="backend"]').textContent).toContain('检测中')
  expect(host.querySelector('.connection').getAttribute('aria-busy')).toBe('true')
  system.backendStatus = 'healthy'
  system.databaseStatus = 'unavailable'
  system.databaseError = { message: '数据库暂时不可用' }
  await nextTick()
  expect(host.querySelector('[data-probe="backend"]').textContent).toContain('正常')
  expect(host.querySelector('[data-probe="database"]').textContent).toContain('数据库暂时不可用')
})
