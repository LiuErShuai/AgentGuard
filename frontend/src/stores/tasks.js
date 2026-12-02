import { defineStore } from 'pinia'
import { ref } from 'vue'
import { useApprovalStore } from './approvals.js'

export const useTaskStore = defineStore('tasks', () => {
  const auth = useApprovalStore()
  const statistics = ref(null)
  const resources = ref(null)
  const recent = ref([])
  const lastEvent = ref(null)
  const connected = ref(false)
  let subscription
  let generation = 0
  let cursor = 0
  let pendingRefresh

  async function refreshOverview() {
    const revision = generation
    const [counts, tasks, capacity] = await Promise.all([
      auth.fetch('/tasks/statistics'), auth.fetch('/tasks', { page_size: 5 }),
      auth.fetch('/tasks/resources'),
    ])
    if (revision === generation) {
      statistics.value = counts
      recent.value = tasks.items
      resources.value = capacity
    }
  }

  function stop() {
    generation += 1
    subscription?.abort()
    subscription = undefined
    clearTimeout(pendingRefresh)
    statistics.value = null
    resources.value = null
    recent.value = []
    lastEvent.value = null
    connected.value = false
    cursor = 0
  }

  async function follow() {
    if (subscription || !auth.session) return
    subscription = new AbortController()
    const { signal } = subscription
    refreshOverview().catch(() => {})
    while (!signal.aborted) {
      try {
        await auth.followStream('/tasks/stream', cursor, signal, (event) => {
          if (signal.aborted) return
          if (event.event_type === 'task_reset') {
            refreshOverview().catch(() => {})
            lastEvent.value = event
            return
          }
          if (event.event_id <= cursor) return
          cursor = event.event_id
          connected.value = true
          lastEvent.value = event
          clearTimeout(pendingRefresh)
          pendingRefresh = setTimeout(() => { refreshOverview().catch(() => {}) }, 350)
        })
      } catch {
        if (!signal.aborted) connected.value = false
      }
      if (!signal.aborted) await new Promise((resolve) => setTimeout(resolve, 900))
    }
  }

  return { statistics, resources, recent, lastEvent, connected, refreshOverview, stop, follow }
})
