import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { chromium } from 'playwright-core'
import { frontendOrigin, localConfig } from '../local-config.js'

const qa = JSON.parse(await readFile(process.argv[2], 'utf8'))
const owner = qa.headers['X-AgentGuard-Workflow-Owner']
const origin = frontendOrigin(localConfig())
const browser = await chromium.launch({ channel: 'msedge' })
const page = await browser.newPage({ viewport: { width: 1480, height: 1080 }, acceptDownloads: true })
page.setDefaultTimeout(35_000)
const errors = []
page.on('pageerror', (problem) => errors.push(problem.message))
await page.addInitScript((key) => {
  if (window === window.top) localStorage.setItem('agentguard-workflow-owner', key)
}, owner)

try {
  await page.goto(origin + '/risks?assessment=' + qa.first_id)
  const top = page.getByRole('region', { name: '风险评分', exact: true })
  await top.waitFor()
  await page.getByRole('img', { name: '类别分布图' }).waitFor()
  const tabs = page.getByRole('navigation', { name: '风险工作台' })
  const form = page.getByRole('region', { name: '启动风险评估' })
  await form.getByLabel('工作流', { exact: true }).selectOption(qa.next_run)
  const assessment = page.waitForResponse((response) =>
    response.request().method() === 'POST' && response.url().endsWith('/risk-assessments'))
  await form.getByRole('button', { name: '生成风险评估' }).click()
  const assessed = await assessment
  assert.equal(assessed.status(), 201)
  const detail = await assessed.json()
  assert.equal(detail.commit_sha, qa.scope.commit_sha)
  await top.getByText(detail.commit_sha, { exact: true }).waitFor()
  await page.getByRole('region', { name: '评分依据' }).getByText('未知', { exact: true }).first().waitFor()
  if (process.argv[3]) await page.screenshot({ path: process.argv[3] })

  await tabs.getByRole('button', { name: '风险与证据' }).click()
  await page.getByRole('img', { name: '风险证据关系图' }).waitFor()
  const selected = detail.result.findings.find((row) => row.rule_ids.includes('API-001')) || detail.result.findings[0]
  assert.ok(selected?.evidence_refs.length)
  await page.getByLabel('在图中聚焦').selectOption(selected.finding_id)
  await page.getByRole('region', { name: '风险条目' }).getByText(selected.evidence_refs[0], { exact: true }).waitFor()
  await page.getByText(/^节点与关系/).click()
  await page.getByRole('button', { name: /^finding/ }).first().click()
  await page.getByRole('region', { name: '验证建议' }).waitFor()

  await tabs.getByRole('button', { name: '历史比较' }).click()
  const history = page.getByRole('region', { name: '历史比较结果' })
  await history.getByText('新增', { exact: true }).first().waitFor()
  assert.ok((await page.request.get(origin + '/api/v1/risk-assessments/' + detail.id + '/history', { headers: qa.headers })).ok())

  await tabs.getByRole('button', { name: '报告', exact: true }).click()
  const reports = page.getByRole('region', { name: '报告阅览' })
  await reports.getByRole('button', { name: '生成报告' }).click()
  const chooser = reports.getByLabel('报告格式')
  await chooser.selectOption('markdown')
  await reports.getByLabel('报告正文').getByText(/风险详细分析/).waitFor()
  await chooser.selectOption('html')
  const frame = reports.locator('iframe[title="HTML 风险报告预览"]')
  await frame.waitFor()
  assert.equal(await frame.getAttribute('sandbox'), '')
  await frame.contentFrame().getByRole('heading', { name: 'AgentGuard 风险评估' }).waitFor()
  const saved = page.waitForEvent('download')
  await reports.getByRole('button', { name: '下载报告' }).click()
  const downloaded = await saved
  assert.match(downloaded.suggestedFilename(), /agentguard-risk-.*\.html$/)
  assert.ok((await readFile(await downloaded.path(), 'utf8')).includes(detail.commit_sha))
  assert.deepEqual(errors, [])
  console.log('PASS Edge risk creation, overview charts, finding evidence, history, safe preview and report download')
} finally {
  await browser.close()
}
