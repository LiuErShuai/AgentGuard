import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, expect, it, vi } from 'vitest'
import * as api from '../src/api/llm.js'
import { useLLMStore } from '../src/stores/llm.js'

vi.mock('../src/api/llm.js', async (importOriginal) => {
  const actual = await importOriginal()
  return { ...actual, runModel: vi.fn(), streamModel: vi.fn() }
})

beforeEach(() => {
  setActivePinia(createPinia())
  vi.resetAllMocks()
})

it('decodes complete SSE messages with CRLF and multiple data lines', () => {
  expect(api.readEvent('event: token\r\ndata: {\r\ndata: "text": "结果" }'))
    .toEqual(['token', { text: '结果' }])
  expect(api.readEvent(': heartbeat')).toBeNull()
})

it('publishes actual stream events, prevents duplicate sends and aborts the active request', async () => {
  let upstream
  api.streamModel.mockImplementation((_, signal, consume) => {
    upstream = signal
    consume('token', { text: '初始输出' })
    return new Promise((_, reject) => signal.addEventListener('abort', () => reject(new Error('aborted'))))
  })
  const store = useLLMStore()
  const pending = store.submit('stream', { text: 'Question' })
  expect(store.reply).toBe('初始输出')
  expect(await store.submit('stream', {})).toBeNull()
  store.stop()
  expect(upstream.aborted).toBe(true)
  await pending
  expect(store.stopped).toBe(true)
  expect(store.busy).toBe(false)
  expect(store.actionError).toBe('')
})

it('shows structured output, metadata-only tool trail and API errors', async () => {
  const store = useLLMStore()
  api.runModel.mockResolvedValueOnce({ structured_data: { summary: 'AST' }, content: '',
    usage: { total_tokens: 10 }, tool_calls: [{ name: 'get_project_info', status: 'completed' }] })
    .mockRejectedValueOnce(new Error('Connection rejected'))
  await store.submit('structured', { text: 'Question' })
  expect(store.result.structured_data.summary).toBe('AST')
  expect(store.result.usage.total_tokens).toBe(10)
  expect(store.trail[0].name).toBe('get_project_info')
  await store.submit('chat', { text: 'Again' })
  expect(store.actionError).toBeTruthy()
  expect(store.result).toBeNull()
})
