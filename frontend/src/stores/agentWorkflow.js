import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import * as api from '../api/agentWorkflow.js'

export const finished = (status) => ['COMPLETED', 'PARTIAL', 'FAILED', 'CANCELLED'].includes(status)
export const workflowActive = (status) => ['PENDING', 'RUNNING'].includes(status)

export const useAgentWorkflowStore = defineStore('agentWorkflow', () => {
  const selection = ref(null)
  const activeId = ref(null)
  const error = ref('')
  const loading = ref(false)
  const events = ref([])
  const executions = ref([])
  const usage = ref({})
  const checkpoints = ref([])
  let controller
  let revision = 0
  let cursor = 0
  const agentStates = computed(() => {
    const map = Object.fromEntries(executions.value.map((agent) => [agent.agent_name, agent]))
    for (const row of events.value) {
      if (!row.agent_name) continue
      const current = map[row.agent_name]
      if (current?.created_at && new Date(current.created_at).getTime() > Date.parse(row.timestamp)) continue
      const status = row.message.split(' · ').at(-1)
      map[row.agent_name] = { ...current, status }
    }
    return map
  })

  async function refresh(id, version) {
    const [run, agents, saved] = await Promise.all([
      api.getWorkflow(id), api.getWorkflowAgents(id), api.getWorkflowCheckpoints(id),
    ])
    if (revision !== version) return
    selection.value = run
    executions.value = agents.items
    usage.value = agents.usage
    checkpoints.value = saved.items
  }

  async function watchRun(id, options = {}) {
    controller?.abort()
    controller = new AbortController()
    const signal = controller.signal
    const version = ++revision
    if (activeId.value !== id) {
      activeId.value = id
      events.value = []
      selection.value = null
      executions.value = []
      usage.value = {}
      checkpoints.value = []
      cursor = 0
    }
    loading.value = true
    error.value = ''
    let streamStarted = false
    try {
      await refresh(id, version)
      if (signal.aborted) return
      loading.value = false
      streamStarted = true
      await api.readWorkflowStream(id, cursor, signal, (event) => {
        if (signal.aborted || event.event_id <= cursor || event.workflow_run_id !== id) return
        cursor = event.event_id
        events.value = [...events.value, event].slice(-150)
        if (selection.value && workflowActive(selection.value.status)) {
          selection.value = { ...selection.value, status: event.status, progress: event.progress,
            current_node: event.node_name || selection.value.current_node }
        }
      })
      if (!signal.aborted) {
        await refresh(id, version)
        if (workflowActive(selection.value?.status) && !options.retried) {
          return watchRun(id, { retried: true })
        }
        if (workflowActive(selection.value?.status)) error.value = '事件流已断开，可以重新连接。'
      }
    } catch (problem) {
      if (!signal.aborted) {
        if (streamStarted && problem instanceof TypeError && !options.retried) {
          return watchRun(id, { retried: true })
        }
        error.value = streamStarted && problem instanceof TypeError
          ? '事件流已断开，可以重新连接。'
          : problem.message
      }
    } finally {
      if (revision === version) loading.value = false
    }
  }

  function stop() {
    controller?.abort()
    revision += 1
    loading.value = false
  }

  return { selection, activeId, error, loading, events, executions, usage, checkpoints, agentStates, watchRun, stop }
})
