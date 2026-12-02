import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import * as api from '../src/api/riskAssessment.js'
import { selectableBaseline, useRiskAssessmentStore } from '../src/stores/riskAssessment.js'

vi.mock('../src/api/riskAssessment.js', () => ({
  getAssessment: vi.fn(), getRiskGraph: vi.fn(), getRiskHistory: vi.fn(),
  listReports: vi.fn(), getAssessments: vi.fn(), makeReport: vi.fn(),
}))

describe('risk assessment console', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.resetAllMocks()
    api.getRiskGraph.mockResolvedValue({ graph: { nodes: [] } })
    api.getRiskHistory.mockResolvedValue({ items: [] })
    api.listReports.mockResolvedValue({ items: [] })
  })

  it('only suggests historical snapshots in the selected project', () => {
    const current = { project_id: 3, commit_sha: 'new', created_at: '2026-10-01' }
    expect(selectableBaseline(current, { project_id: 3, commit_sha: 'old', created_at: '2026-09-01' })).toBe(true)
    expect(selectableBaseline(current, { ...current, project_id: 2 })).toBe(false)
    expect(selectableBaseline(current, current)).toBe(false)
    expect(selectableBaseline(current, { ...current, commit_sha: 'future', created_at: '2027' })).toBe(false)
  })

  it('ignores slower responses from another assessment', async () => {
    let finish
    api.getAssessment.mockReturnValueOnce(new Promise((resolve) => { finish = resolve }))
      .mockResolvedValueOnce({ id: 'latest', score: null })
    const store = useRiskAssessmentStore()
    const old = store.select('old')
    await store.select('latest')
    finish({ id: 'old', score: 42 })
    await old
    expect(store.selected).toEqual({ id: 'latest', score: null })
  })

  it('generates a report from only the selected assessment', async () => {
    api.getAssessment.mockResolvedValue({ id: 'current' })
    api.makeReport.mockResolvedValue({ id: 'report1', version: 1 })
    const store = useRiskAssessmentStore()
    expect(await store.createReport()).toBeNull()
    await store.select('current')
    api.listReports.mockResolvedValue({ items: [{ id: 'report1', version: 1 }] })
    expect(await store.createReport()).toEqual({ id: 'report1', version: 1 })
    expect(api.makeReport).toHaveBeenCalledWith('current')
    expect(store.reports).toHaveLength(1)
  })
})
