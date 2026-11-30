import { defineStore } from 'pinia'
import { reactive, ref } from 'vue'
import * as api from '../api/llm.js'
import { latestRequests } from '../utils/latest.js'
import { normalizeError } from '../utils/error.js'

export const useLLMStore = defineStore('llm', () => {
  const requests = latestRequests()
  const data = reactive({})
  const busy = ref(false)
  const actionError = ref('')
  const reply = ref('')
  const result = ref(null)
  const trail = ref([])
  const stopped = ref(false)
  let active
  const load = (key, fn) => requests.run(key, fn, (value) => { data[key] = value })

  function initialize() {
    return Promise.all([health(), load('models', api.getModels), load('tools', api.getTools),
      load('prompts', api.listPrompts)])
  }
  function health(probe = false) { return load('health', (options) => api.getModelHealth(probe, options)) }
  function versions(id) {
    data.versions = null
    data.preview = null
    requests.cancel('preview')
    return load('versions', (options) => api.promptVersions(id, options))
  }
  function preview(id, body) { return load('preview', (options) => api.previewPrompt(id, body, options)) }
  function history(page = 1, status) {
    return Promise.all([load('calls', (options) => api.listCalls({ page, status: status || undefined }, options)),
      load('usage', api.getUsage)])
  }
  function detail(id) { return load('call', (options) => api.callDetail(id, options)) }

  async function submit(mode, payload) {
    if (busy.value) return null
    const controller = new AbortController()
    active = controller
    busy.value = true
    stopped.value = false
    reply.value = actionError.value = ''
    result.value = null
    trail.value = []
    try {
      if (mode === 'stream') {
        await api.streamModel(payload, controller.signal, (event, row) => {
          if (controller.signal.aborted) return
          if (event === 'token') reply.value += row.text
          if (event === 'tool_result') trail.value.push(row)
          if (event === 'error') actionError.value = row.message
          if (event === 'done') result.value = row
        })
      } else {
        const row = await api.runModel(mode, payload, controller.signal)
        if (!controller.signal.aborted) {
          result.value = row
          reply.value = row.content
          trail.value = row.tool_calls
        }
      }
      return result.value
    } catch (error) {
      if (!controller.signal.aborted) actionError.value = normalizeError(error).message
      return null
    } finally {
      if (active === controller) {
        active = null
        busy.value = false
      }
    }
  }
  function stop() {
    if (active) {
      active.abort()
      stopped.value = true
    }
  }
  return { data, busy, actionError, stopped, reply, result, trail, loading: requests.loading,
    errors: requests.errors, initialize, health, versions, preview, history, detail, submit, stop }
})
