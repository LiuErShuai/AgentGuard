import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import * as api from '../src/api/agentWorkflow.js'
import { finished, useAgentWorkflowStore } from '../src/stores/agentWorkflow.js'

vi.mock('../src/api/agentWorkflow.js', () => ({
  getWorkflow: vi.fn(),
  getWorkflowAgents: vi.fn(),
  getWorkflowCheckpoints: vi.fn(),
  readWorkflowStream: vi.fn(),
}))

describe('workflow state and SSE', () => {
  beforeEach(() => {
    vi.resetAllMocks()
    setActivePinia(createPinia())
    api.getWorkflowAgents.mockResolvedValue({ items: [], usage: {} })
    api.getWorkflowCheckpoints.mockResolvedValue({ items: [] })
  })

  it('records cursor, ignores replay and foreign events, and reloads paused state', async () => {
    api.getWorkflow.mockResolvedValueOnce({ id: 'run', status: 'RUNNING' })
      .mockResolvedValue({ id: 'run', status: 'PAUSED', progress: 92 })
    api.readWorkflowStream.mockImplementation(async (id, after, signal, accept) => {
      expect(signal.aborted).toBe(false)
      if (after !== 0) return
      const frame = { workflow_run_id: id, event_id: 2, status: 'RUNNING',
        agent_name: 'knowledge', message: '知识检索 · RUNNING' }
      accept({ ...frame, workflow_run_id: 'another', event_id: 1 })
      accept(frame)
      accept(frame)
    })
    const store = useAgentWorkflowStore()
    await store.watchRun('run')
    expect(store.events).toHaveLength(1)
    expect(store.agentStates.knowledge.status).toBe('RUNNING')
    expect(store.selection.status).toBe('PAUSED')
    await store.watchRun('run')
    expect(api.readWorkflowStream.mock.calls[1][1]).toBe(2)
    expect(finished(store.selection.status)).toBe(false)
  })

  it('resets prior data when selecting another run', async () => {
    api.getWorkflow.mockImplementation(async (id) => ({ id, status: 'COMPLETED' }))
    api.readWorkflowStream.mockImplementation(async (id, after, signal, receive) => {
      expect(after).toBe(0)
      receive({ workflow_run_id: id, event_id: 1, status: 'COMPLETED' })
    })
    const store = useAgentWorkflowStore()
    await store.watchRun('first')
    await store.watchRun('second')
    expect(store.events.map((event) => event.workflow_run_id)).toEqual(['second'])
    expect(finished(store.selection.status)).toBe(true)
  })

  it('reconnects a broken network stream from the last event at most once', async () => {
    api.getWorkflow.mockResolvedValue({ id: 'run', status: 'RUNNING' })
    api.readWorkflowStream.mockImplementationOnce(async (id, after, signal, receive) => {
      receive({ workflow_run_id: id, event_id: 7, status: 'RUNNING' })
      throw new TypeError('connection reset')
    }).mockRejectedValue(new TypeError('still offline'))

    const store = useAgentWorkflowStore()
    await store.watchRun('run')

    expect(api.readWorkflowStream.mock.calls.map((call) => call[1])).toEqual([0, 7])
    expect(store.events.map((event) => event.event_id)).toEqual([7])
    expect(store.error).toContain('可以重新连接')
  })
})
