import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, expect, it, vi } from 'vitest'
import * as api from '../src/api/projects.js'
import { useProjectsStore } from '../src/stores/projects.js'
import { RequestError } from '../src/utils/error.js'

vi.mock('../src/api/projects.js', () => ({
  getProjects: vi.fn(), getProject: vi.fn(), getProjectStatistics: vi.fn(),
  createProject: vi.fn(), updateProject: vi.fn(), deleteProject: vi.fn(),
  refreshProject: vi.fn(),
}))
const repo = { id: 4, name: '实际仓库', status: 'active' }
const result = (items, { page = 1, page_size = 20, total = items.length } = {}) =>
  ({ items, page, page_size, total })
const stats = { total: 1, active: 1, empty: 0, missing: 0, invalid: 0, unavailable: 0 }

beforeEach(() => {
  vi.resetAllMocks()
  setActivePinia(createPinia())
  api.getProjects.mockResolvedValue(result([repo]))
  api.getProjectStatistics.mockResolvedValue(stats)
})

it('加载空列表与分页、搜索、状态和排序参数', async () => {
  const store = useProjectsStore()
  store.page = 2
  store.pageSize = 10
  store.keyword = ' Search '
  store.statusFilter = 'empty'
  store.sortBy = 'name'
  store.sortOrder = 'asc'
  api.getProjects.mockResolvedValueOnce(result([], { page: 2, total: 10, page_size: 10 }))
    .mockResolvedValueOnce(result([], { page_size: 10 }))
  const loading = store.loadList()
  expect(store.loading).toBe(true)
  expect(api.getProjects.mock.calls[0][0]).toMatchObject({
    page: 2, page_size: 10, keyword: 'Search', status: 'empty', sort_by: 'name', sort_order: 'asc',
  })
  await loading
  expect(store).toMatchObject({ loading: false, page: 1, total: 0, projects: [] })
})

it('搜索切换时取消请求并忽略晚到结果', async () => {
  const store = useProjectsStore()
  let complete
  api.getProjects.mockReturnValueOnce(new Promise((resolve) => { complete = resolve }))
  const previous = store.loadList()
  store.keyword = 'New'
  await store.loadList()
  expect(api.getProjects.mock.calls[0][1].signal.aborted).toBe(true)
  complete(result([{ id: 7, name: '旧项目' }]))
  await previous
  expect(store.projects).toEqual([repo])
})

it('加载详情，失效 ID 时清空旧项目并保留错误码', async () => {
  const store = useProjectsStore()
  api.getProject.mockResolvedValueOnce(repo).mockRejectedValueOnce(
    new RequestError('项目不存在', { status: 404, code: 'PROJECT_NOT_FOUND' }))
  await store.loadDetail(4)
  expect(store.currentProject).toEqual(repo)
  await store.loadDetail(99)
  expect(store.currentProject).toBeNull()
  expect(store.detailError.status).toBe(404)
})

it('新增时禁止重复提交，获取真实列表及统计', async () => {
  const store = useProjectsStore()
  api.createProject.mockResolvedValue(repo)
  const pending = store.create(repo)
  await store.create(repo)
  await pending
  expect(api.createProject).toHaveBeenCalledTimes(1)
  expect(store.projects).toEqual([repo])
  expect(store.statistics).toEqual(stats)
})

it('编辑及刷新写回当前详情，删除后重新计算页码和统计', async () => {
  const store = useProjectsStore()
  store.currentProject = repo
  api.updateProject.mockResolvedValue({ ...repo, name: '更新' })
  await store.update(4, { name: '更新' })
  expect(store.currentProject.name).toBe('更新')
  api.refreshProject.mockResolvedValue({ ...repo, status: 'missing' })
  await store.refresh(4)
  expect(store.currentProject.status).toBe('missing')
  api.getProjects.mockResolvedValue(result([]))
  api.getProjectStatistics.mockResolvedValue({ ...stats, total: 0, active: 0 })
  store.page = 2
  await store.remove(4)
  expect(api.deleteProject).toHaveBeenCalledWith(4)
  expect(store).toMatchObject({ currentProject: null, page: 1, total: 0 })
  expect(store.statistics.total).toBe(0)
})

it('请求失败时列表保留提示，统计无伪造数值，写入错误交给表单', async () => {
  const store = useProjectsStore()
  const problem = new RequestError('服务暂时不可用', { status: 503 })
  api.getProjects.mockRejectedValue(problem)
  api.getProjectStatistics.mockRejectedValue(problem)
  api.createProject.mockRejectedValue(problem)
  await Promise.all([store.loadList(), store.loadStatistics()])
  expect(store.error).toMatch('暂时不可用')
  expect(store.statisticsError).toMatch('暂时不可用')
  expect(store.statistics).toBeNull()
  await expect(store.create(repo)).rejects.toBe(problem)
  expect(store.mutating).toBe(false)
})
