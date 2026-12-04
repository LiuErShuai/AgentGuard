// @vitest-environment jsdom
import { createPinia, setActivePinia } from 'pinia'
import { createApp } from 'vue'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import * as api from '../src/api/riskAssessment.js'
import RiskNarrative from '../src/components/risk/RiskNarrative.vue'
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

it('labels verified facts separately from scoped inferences and unknowns', () => {
  const node = document.createElement('div')
  const app = createApp(RiskNarrative, { finding: {
    description: 'The new return expression is total * 3.',
    narrative: {
      facts: [{ evidence_ref: 'ev_formula' }],
      inferences: [{ statement: 'Existing callers may need checks.', scope: 'Order totals' }],
      unknowns: ['Production impact'],
    },
  } })
  app.mount(node)
  try {
    expect([...node.querySelectorAll('strong')].map((el) => el.textContent))
      .toEqual(['代码事实', '风险推断', '未知内容'])
    expect(node.querySelector('p').textContent).toBe('The new return expression is total * 3.')
    expect(node.querySelector('code').textContent).toBe('ev_formula')
    expect(node.textContent).toContain('适用范围 Order totals')
    expect(node.textContent).toContain('Production impact')
  } finally {
    app.unmount()
  }
})
