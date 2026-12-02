import { apiPrefix, request } from './request.js'
import { workflowOwner } from './agentWorkflow.js'
import { readEvent } from './llm.js'

export const auth = (token) => ({ Authorization: 'Bearer ' + token })
const root = '/approvals'
const item = (id) => root + '/' + encodeURIComponent(id)
export const profile = (token) => request.get('/approval-session', { headers: auth(token) })
export const list = (token, pending = false) => request.get(root + (pending ? '/my-pending' : ''), { headers: auth(token) })
export const detail = (token, id) => request.get(item(id), { headers: auth(token) })
export const create = (token, body) => request.post(root, body, { headers: { ...auth(token), 'X-AgentGuard-Workflow-Owner': workflowOwner() } })
export const operate = (token, id, operation, body) => request.post(item(id) + '/' + operation, body, {
  headers: operation === 'revision-report' ? { ...auth(token), 'X-AgentGuard-Workflow-Owner': workflowOwner() } : auth(token),
})
export const get = (token, path, params) => request.get(path, { headers: auth(token), params })
const ownedHeaders = (token) => ({ ...auth(token), 'X-AgentGuard-Workflow-Owner': workflowOwner() })
export const getOwned = (token, path, params) => request.get(path, { headers: ownedHeaders(token), params })
export const downloadOwned = (token, path, params) => request.get(path, {
  headers: ownedHeaders(token), params, responseType:'blob',
})
export const post = (token, path, body) => request.post(path, body, { headers: auth(token) })
export const update = (token, path, body) => request.put(path, body, { headers: auth(token) })
export const postOwned = (token, path, body) => request.post(path, body, {
  headers: ownedHeaders(token),
})
export const download = (token, path) => request.get(path, { headers: auth(token), responseType: 'blob' })
export const longPost = (token, path, body) => request.post(path, body, { headers: auth(token), timeout: 0 })

export const stream = (token, id, after, signal, receive) => readStream(token, item(id) + '/stream', after, signal, receive)
export const notificationsStream = (token, after, signal, receive) => readStream(token, '/notifications/stream', after, signal, receive)

export async function readStream(token, path, after, signal, receive) {
  const response = await fetch(apiPrefix + path + '?after=' + after, {
    signal, headers: { ...auth(token), Accept: 'text/event-stream' },
  })
  if (!response.ok || !response.body) throw new Error('审批事件流暂不可用。')
  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  try {
    while (true) {
      const { value, done } = await reader.read()
      if (done) return
      buffer += decoder.decode(value, { stream: true })
      const blocks = buffer.split(/\r?\n\r?\n/)
      buffer = blocks.pop()
      if (buffer.length > 100_000) throw new Error('审批事件超出允许大小。')
      for (const block of blocks) {
        const parsed = readEvent(block)
        if (parsed) receive(parsed[1])
      }
    }
  } finally {
    await reader.cancel().catch(() => {})
    reader.releaseLock()
  }
}
