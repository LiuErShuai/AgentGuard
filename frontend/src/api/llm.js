import { apiPrefix, request } from './request.js'

const root = '/llm'
const prompts = (id) => `${root}/prompts/${encodeURIComponent(id)}`
export const getModelHealth = (probe, options) => request.get(`${root}/health`, { ...options, params: { probe }, timeout: 20_000 })
export const getModels = (options) => request.get(`${root}/models`, options)
export const getTools = (options) => request.get(`${root}/tools`, options)
export const listPrompts = (options) => request.get(`${root}/prompts`, options)
export const promptVersions = (id, options) => request.get(`${prompts(id)}/versions`, options)
export const previewPrompt = (id, body, options) => request.post(`${prompts(id)}/preview`, body, options)
export const listCalls = (params, options) => request.get(`${root}/calls`, { ...options, params })
export const callDetail = (id, options) => request.get(`${root}/calls/${encodeURIComponent(id)}`, options)
export const getUsage = (options) => request.get(`${root}/usage`, options)
export const runModel = (mode, body, signal) => request.post(
  `${root}/${{ chat: 'chat', tools: 'tool-calling/run', structured: 'structured' }[mode]}`, body,
  { signal, timeout: 365_000 },
)

export function readEvent(block) {
  const lines = block.split(/\r?\n/)
  const name = lines.find((line) => line.startsWith('event:'))?.slice(6).trim()
  const data = lines.filter((line) => line.startsWith('data:')).map((line) => line.slice(5).trimStart())
  return name && data.length ? [name, JSON.parse(data.join('\n'))] : null
}

export async function streamModel(body, signal, receive) {
  const response = await fetch(`${apiPrefix}${root}/chat/stream`, {
    method: 'POST', signal, headers: { 'Content-Type': 'application/json', Accept: 'text/event-stream' },
    body: JSON.stringify(body),
  })
  if (!response.ok || !response.body || !response.headers.get('content-type')?.includes('text/event-stream')) {
    const error = await response.json().catch(() => null)
    throw new Error(error?.message || '无法打开模型输出流。')
  }
  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  let terminal = false
  try {
    while (!terminal) {
      const { done, value } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true })
      const events = buffer.split(/\r?\n\r?\n/)
      buffer = events.pop()
      for (const event of events) {
        const parsed = readEvent(event)
        if (!parsed) continue
        receive(...parsed)
        if (['done', 'error'].includes(parsed[0])) { terminal = true; break }
      }
      if (buffer.length > 150_000) throw new Error('模型事件超出允许大小。')
    }
    if (!terminal) throw new Error('模型输出流提前断开。')
  } finally {
    await reader.cancel().catch(() => {})
    reader.releaseLock()
  }
}
