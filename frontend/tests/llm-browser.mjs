import assert from 'node:assert/strict'
import { chromium } from 'playwright-core'
import { frontendOrigin, localConfig } from '../local-config.js'

const origin = frontendOrigin(localConfig())
const scope = JSON.parse(process.env.AGENTGUARD_E2E_LLM_SCOPE || '{}')
assert.ok(scope.project_id && scope.knowledge_base_id && scope.commit_sha)
const browser = await chromium.launch({ channel: 'msedge' })
const page = await browser.newPage({ viewport: { width: 1480, height: 1100 } })
page.setDefaultTimeout(30_000)
const errors = []
page.on('pageerror', (error) => errors.push(error.message))
const region = (name) => page.getByRole('region', { name, exact: true })
const button = (name, within = page) => within.getByRole('button', { name, exact: true })
const work = page.getByRole('navigation', { name: '模型工作区' })
const form = region('模型请求')
const output = region('模型响应')
const prompt = form.getByRole('textbox', { name: '问题' })

async function send(question, endpoint) {
  await prompt.fill(question)
  const pending = page.waitForResponse((reply) => reply.request().method() === 'POST' && reply.url().endsWith(endpoint))
  await button('发送请求', form).click()
  const res = await pending
  if (res.status() !== 200) assert.equal(res.status(), 200, await res.text())
  return res
}

try {
  await page.goto(`${origin}/llm`)
  const health = page.getByRole('complementary', { name: '模型状态' })
  await button('检测连接', health).click()
  await health.getByText('连接正常', { exact: true }).waitFor()
  await button('提示模板', work).click()
  const templates = region('提示模板管理')
  await templates.getByLabel('模板', { exact: true }).selectOption('code_explanation')
  await templates.getByLabel('预览版本').selectOption('1')
  await templates.getByRole('textbox', { name: '变量 question' }).fill('Python AST')
  await button('校验并预览', templates).click()
  await templates.locator('pre').getByText(/Python AST/).waitFor()
  await button('模型试验台', work).click()
  const chat = await send('用一句话解释 Python AST。', '/llm/chat')
  const answered = await chat.json()
  assert.ok(answered.content && answered.usage.total_tokens > 0)
  await output.locator('pre').waitFor()
  await form.getByLabel('调用模式').selectOption('structured')
  const json = await (await send('用简短 JSON 说明 Python AST，证据列表为空。', '/llm/structured')).json()
  assert.ok(json.structured_data.summary && json.usage.total_tokens > 0)
  await output.getByText(/"summary"/).waitFor()
  await form.getByLabel('调用模式').selectOption('stream')
  const stream = await send('用三句话说明 AST 在代码检查、导航与重构中的意义。', '/llm/chat/stream')
  assert.match(stream.headers()['content-type'], /text\/event-stream/)
  await output.locator('p').filter({ hasText: /^请求 [\da-f-]{36}$/ }).waitFor()
  assert.ok((await output.locator('pre').innerText()).trim())
  assert.match(await health.locator('.llm-usage').innerText(), /输出\s*\d+/)
  await form.getByLabel('调用模式').selectOption('tools')
  await form.getByText('项目范围和只读工具', { exact: true }).click()
  await form.getByLabel('项目 ID', { exact: true }).fill(String(scope.project_id))
  await form.getByLabel('知识库 ID', { exact: true }).fill(String(scope.knowledge_base_id))
  await form.getByLabel('完整提交 SHA', { exact: true }).fill(scope.commit_sha)
  await form.getByLabel('授权向对话模型发送所选项目范围内的证据').check()
  await form.getByLabel('search_project_knowledge', { exact: true }).check()
  const tool = await (await send(
    `立即调用 search_project_knowledge，参数 project_id=${scope.project_id}，knowledge_base_id=${scope.knowledge_base_id}，query=OrderService create_order。根据返回的真实证据引用文件路径。`,
    '/llm/tool-calling/run',
  )).json()
  assert.ok(tool.tool_calls.some((item) => item.name === 'search_project_knowledge' && item.status === 'completed'))
  assert.match(tool.content, /order\.py/)
  await output.getByText('search_project_knowledge', { exact: true }).waitFor()
  if (process.env.AGENTGUARD_SCREENSHOT) await page.screenshot({ path: process.env.AGENTGUARD_SCREENSHOT })
  await button('调用历史', work).click()
  const log = region('模型调用历史')
  await log.getByRole('button', { name: /^deepseek-flash #/ }).first().click()
  await log.locator('pre').getByText(/search_project_knowledge/).waitFor()
  assert.deepEqual(errors, [])
  console.log('PASS real Edge preview, chat, JSON output, SSE usage, scoped RAG tool and history')
} finally {
  await browser.close()
}
