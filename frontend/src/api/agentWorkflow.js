import { apiPrefix, request } from './request.js'
import { readEvent } from './llm.js'

const root = '/agent-workflows'
const detail = (id) => root + '/' + encodeURIComponent(id)

export function workflowOwner() {
  const name = 'agentguard-workflow-owner'
  let owner = localStorage.getItem(name)
  if (!/^[a-f0-9]{64}$/.test(owner || '')) {
    owner = Array.from(crypto.getRandomValues(new Uint8Array(32)), (byte) =>
      byte.toString(16).padStart(2, '0')).join('')
    localStorage.setItem(name, owner)
  }
  return owner
}

const headers = () => ({ 'X-AgentGuard-Workflow-Owner': workflowOwner() })
export const listAgents = () => request.get('/agents')
export const listWorkflows = (page = 1, project) => request.get(root, {
  headers: headers(), params: { page, project_id: project || undefined },
})
export const startWorkflow = (payload) => request.post(root + '/change-safety/run', payload, { headers: headers() })
export const getWorkflow = (id) => request.get(detail(id), { headers: headers() })
export const getWorkflowAgents = (id) => request.get(detail(id) + '/agents', { headers: headers() })
export const getWorkflowCheckpoints = (id) => request.get(detail(id) + '/checkpoints', { headers: headers() })
export const resumeWorkflow = (id, decision) => request.post(detail(id) + '/resume', { decision }, { headers: headers() })
export const cancelWorkflow = (id) => request.post(detail(id) + '/cancel', null, { headers: headers() })

export async function readWorkflowStream(id, after, signal, receive) {
  const response = await fetch(apiPrefix + detail(id) + '/stream?after=' + after, {
    signal, headers: { ...headers(), Accept: 'text/event-stream' },
  })
  if (!response.ok || !response.body || !response.headers.get('content-type')?.includes('text/event-stream')) {
    const error = await response.json().catch(() => null)
    throw new Error(error?.message || '无法连接工作流事件流。')
  }
  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let pending = ''
  try {
    while (true) {
      const { done, value } = await reader.read()
      if (done) return
      pending += decoder.decode(value, { stream: true })
      const events = pending.split(/\r?\n\r?\n/)
      pending = events.pop()
      for (const event of events) {
        const frame = readEvent(event)
        if (frame) receive(frame[1])
      }
      if (pending.length > 100_000) throw new Error('工作流事件超出大小限制。')
    }
  } finally {
    await reader.cancel().catch(() => {})
    reader.releaseLock()
  }
}
