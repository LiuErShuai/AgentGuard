import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import * as api from '../src/api/approvals.js'
import { useApprovalStore } from '../src/stores/approvals.js'

vi.mock('../src/api/approvals.js', () => ({
  profile: vi.fn(), detail: vi.fn(), stream: vi.fn(), notificationsStream: vi.fn(), get: vi.fn(),
}))

describe('approval session and event isolation', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    const data = new Map()
    vi.stubGlobal('sessionStorage', {
      setItem: (key, value) => data.set(key, value),
      getItem: (key) => data.get(key) ?? null,
      removeItem: (key) => data.delete(key),
    })
    vi.resetAllMocks()
    api.notificationsStream.mockImplementation((token, after, signal) =>
      new Promise((resolve) => signal.addEventListener('abort', resolve, { once:true })))
  })
  afterEach(() => vi.unstubAllGlobals())
  it('restores only a server-validated identity and clears private data on logout', async () => {
    sessionStorage.setItem('agentguard-approval-session', 'old')
    api.profile.mockRejectedValueOnce(new Error('invalid'))
    const store = useApprovalStore()
    await store.restore()
    expect(store.session).toBeNull()
    expect(sessionStorage.getItem('agentguard-approval-session')).toBeNull()
    api.profile.mockResolvedValue({ actor_id:'operator', projects:{ 1:['REVIEWER'] } })
    await store.signIn('fixture')
    expect(store.session.actor_id).toBe('operator')
    store.signOut()
    expect(store.session).toBeNull()
    expect(store.notices).toEqual([])
  })
  it('deduplicates approval events and aborts old transports', async () => {
    api.profile.mockResolvedValue({ actor_id:'operator' })
    api.detail.mockImplementation(async (_, id) => ({ id, status:'PENDING' }))
    api.get.mockResolvedValue({ items:[] })
    let callbacks = []
    api.stream.mockImplementation((token, id, after, signal, receive) => {
      callbacks.push({ signal, receive })
      return new Promise((resolve) => signal.addEventListener('abort', resolve, { once:true }))
    })
    const store = useApprovalStore()
    await store.signIn('fixture')
    const first = store.follow('first')
    await vi.waitFor(() => expect(callbacks).toHaveLength(1))
    callbacks[0].receive({ id:3 })
    callbacks[0].receive({ id:3 })
    expect(store.events).toHaveLength(1)
    const second = store.follow('second')
    await vi.waitFor(() => expect(callbacks).toHaveLength(2))
    expect(callbacks[0].signal.aborted).toBe(true)
    callbacks[0].receive({ id:4 })
    expect(store.events).toHaveLength(0)
    store.signOut()
    await Promise.all([first, second])
  })
})
