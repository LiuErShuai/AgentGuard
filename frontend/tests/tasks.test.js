import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { useApprovalStore } from '../src/stores/approvals.js'
import { useTaskStore } from '../src/stores/tasks.js'

vi.mock('../src/api/approvals.js', () => ({
  profile:vi.fn(() => Promise.resolve({ actor_id:'developer' })),
  notificationsStream:vi.fn((_token, _after, signal) => new Promise((resolve) => signal.addEventListener('abort', resolve, { once:true }))),
  get:vi.fn((_token, path) => Promise.resolve(path.endsWith('statistics') ? { by_status:{} } : { items:[] })),
  readStream:vi.fn(),
}))
import * as api from '../src/api/approvals.js'

describe('shared task event cursor', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.stubGlobal('sessionStorage', { setItem:vi.fn(), removeItem:vi.fn() })
  })

  it('deduplicates events, retains the cursor on reconnect and cancels on logout', async () => {
    const auth = useApprovalStore()
    const tasks = useTaskStore()
    let deliver
    api.readStream.mockImplementationOnce(async (_token, _path, _after, _signal, receive) => {
      receive({ event_id:12, status:'RUNNING' })
      receive({ event_id:11, status:'QUEUED' })
    }).mockImplementationOnce((_token, _path, _after, signal, receive) => {
      deliver = receive
      return new Promise((resolve) => signal.addEventListener('abort', resolve, { once:true }))
    })
    await auth.signIn('fixture')
    const run = tasks.follow()
    expect(tasks.lastEvent.status).toBe('RUNNING')
    await vi.waitFor(() => expect(deliver).toBeTypeOf('function'), { timeout:2_000 })
    expect(api.readStream.mock.calls[1][2]).toBe(12)
    deliver({ event_id:12, status:'FAILED' })
    expect(tasks.lastEvent.status).toBe('RUNNING')
    deliver({ event_id:13, status:'COMPLETED' })
    expect(tasks.lastEvent.status).toBe('COMPLETED')
    tasks.stop()
    auth.signOut()
    await run
    expect(tasks.lastEvent).toBeNull()
    vi.unstubAllGlobals()
  })
})
