import { reactive } from 'vue'
import { normalizeError } from './error.js'

export function latestRequests() {
  const pending = new Map()
  /** @type {Record<string, boolean>} */
  const loading = reactive({})
  /** @type {Record<string, string>} */
  const errors = reactive({})

  function cancel(key) {
    pending.get(key)?.abort()
    pending.delete(key)
    loading[key] = false
    errors[key] = ''
  }

  async function run(key, request, publish) {
    cancel(key)
    const controller = new AbortController()
    pending.set(key, controller)
    loading[key] = true
    try {
      const result = await request({ signal: controller.signal })
      if (pending.get(key) === controller) publish(result)
    } catch (error) {
      if (pending.get(key) === controller) errors[key] = normalizeError(error).message
    } finally {
      if (pending.get(key) === controller) {
        pending.delete(key)
        loading[key] = false
      }
    }
  }

  return { run, cancel, loading, errors }
}
