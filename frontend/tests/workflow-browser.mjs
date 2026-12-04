import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { chromium } from 'playwright-core'
import { frontendOrigin, localConfig } from '../local-config.js'

const qa = JSON.parse(await readFile(process.argv[2], 'utf8'))
const owner = qa.headers['X-AgentGuard-Workflow-Owner']
const origin = frontendOrigin(localConfig())
const browser = await chromium.launch({ channel: 'msedge' })
const page = await browser.newPage({ viewport: { width: 1460, height: 1100 } })
page.setDefaultTimeout(30_000)
const errors = []
page.on('pageerror', (err) => errors.push(err.message))
await page.addInitScript((value) => localStorage.setItem('agentguard-workflow-owner', value), owner)

try {
  await page.goto(origin + '/agents?run=' + qa.run_id)
  const progress = page.getByRole('region', { name: '执行进度' })
  const checkpoint = page.getByRole('button', { name: '继续并生成结果' })
  const timeline = page.getByRole('region', { name: '执行记录' })
  const result = page.getByRole('region', { name: '分析结果' })
  const graph = page.getByRole('region', { name: '工作流图' })
  const workflowPath = '/api/v1/agent-workflows/' + qa.run_id
  async function read(url) {
    const response = await page.request.get(origin + url, { headers: qa.headers })
    assert.equal(response.status(), 200)
    return response.json()
  }
  await checkpoint.waitFor({ timeout: 150_000 })
  const before = await read(workflowPath + '/agents')
  const history = await read(workflowPath + '/checkpoints')
  assert.equal(history.items[0].interrupted, true)
  assert.ok(before.items.some((item) => item.agent_name === 'knowledge' && item.status === 'COMPLETED'))
  await checkpoint.click()
  await progress.getByText(/已完成|部分完成/).waitFor({ timeout: 30_000 })
  await result.waitFor()
  const after = await read(workflowPath + '/agents')
  const detail = await read(workflowPath)
  assert.equal(before.items.length, after.items.length)
  assert.equal(detail.commit_sha, qa.payload.commit_sha)
  assert.equal(detail.report.comparison_id, qa.payload.comparison_id)
  assert.ok(detail.report.evidence_registry.some((item) => item.source_type === 'KNOWLEDGE' && item.metadata.document_id))
  assert.ok(detail.report.risk_findings.every((finding) => finding.evidence_refs.every((ref) =>
    detail.report.evidence_registry.some((item) => item.evidence_id === ref))))
  assert.ok(after.usage.total_tokens > 0)
  await timeline.getByText(/已恢复工作流/).waitFor()
  await graph.getByText('知识检索', { exact: true }).waitFor()
  await result.getByText('通过复核的风险', { exact: true }).waitFor()
  if (process.argv[3]) await page.screenshot({ path: process.argv[3] })

  await page.getByRole('button', { name: '角色权限', exact: true }).click()
  await page.getByRole('region', { name: '角色权限' }).getByRole('heading', { name: '主管' }).waitFor()
  await page.getByRole('button', { name: '工作流历史', exact: true }).click()
  await page.getByRole('region', { name: '工作流历史' }).getByRole('button', { name: /比较 #/ }).first().waitFor()
  await page.getByRole('button', { name: '执行分析', exact: true }).click()

  const form = page.getByRole('region', { name: '启动分析' })
  await form.getByLabel('项目', { exact: true }).selectOption(String(qa.payload.project_id))
  await form.getByLabel('Git 比较').selectOption(String(qa.payload.comparison_id))
  await form.getByText('指定专业角色', { exact: true }).click()
  await form.getByRole('checkbox', { name: '变更分析' }).check()
  await form.getByRole('checkbox', { name: /授权将当前历史版本/ }).check()
  const start = page.waitForResponse((response) =>
    response.request().method() === 'POST' && response.url().endsWith('/change-safety/run'))
  await form.getByRole('button', { name: '启动工作流' }).click()
  const started = await start
  assert.equal(started.status(), 202)
  const single = await started.json()
  await page.waitForURL((url) => url.searchParams.get('run') === single.id)
  await progress.getByText(/已完成|部分完成/).waitFor({ timeout: 150_000 })
  const singleDetail = await read('/api/v1/agent-workflows/' + single.id)
  assert.ok(singleDetail.report.specialist_results.change_analysis)
  assert.deepEqual(singleDetail.report.analysis_plan.required_agents, ['change_analysis'])
  assert.deepEqual(errors, [])
  console.log('PASS Edge: durable resume, SSE, graph, history, permissions, evidence, single agent')
} finally {
  await browser.close()
}
