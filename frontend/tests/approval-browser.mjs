import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { chromium } from 'playwright-core'
import { frontendOrigin, localConfig } from '../local-config.js'

const qa = JSON.parse(await readFile(process.argv[2], 'utf8'))
const origin = frontendOrigin(localConfig())
const browser = await chromium.launch({ channel:'msedge' })

async function pageFor(user, tail = '') {
  const ctx = await browser.newContext({ viewport:{ width:1440, height:1050 } })
  await ctx.addInitScript((owner) => localStorage.setItem('agentguard-workflow-owner', owner), qa.workflow_owner)
  const page = await ctx.newPage()
  await page.goto(origin + '/approvals' + tail)
  await page.getByLabel('审批凭据', { exact:true }).fill(qa.tokens[user])
  await page.getByRole('button', { name:'进入审批中心' }).click()
  await page.getByText('当前身份 ' + user).waitFor()
  return page
}

try {
  const developer = await pageFor('developer')
  const form = developer.getByRole('region', { name:'发起审批' })
  await form.getByLabel('风险报告').selectOption(qa.browser_report)
  const create = developer.waitForResponse((reply) => reply.request().method() === 'POST' && reply.url().endsWith('/approvals'))
  await form.getByRole('button', { name:'创建审批' }).click()
  const created = await create
  assert.equal(created.status(), 201)
  const row = await created.json()
  const summary = developer.getByRole('region', { name:'审批快照' })
  await summary.getByText(/待审查/).waitFor()
  const auth = { Authorization:'Bearer ' + qa.tokens.developer }
  const details = await developer.request.get(origin+'/api/v1/approvals/'+row.id, { headers:auth })
  const task = await details.json()
  const who = task.assignments[0].reviewer_id
  const reviewer = await pageFor(who, '?approval=' + row.id)
  await reviewer.getByRole('navigation', { name:'审批中心' }).getByRole('button', { name:'我的待办' }).click()
  await reviewer.getByRole('region', { name:'审批队列' }).getByRole('button', { name:/待审查/ }).waitFor()
  const risk = reviewer.getByRole('region', { name:'风险复核' })
  if (task.snapshot.findings.length) {
    await risk.getByLabel('风险条目').selectOption(task.snapshot.findings[0].finding_id)
    await reviewer.getByLabel('意见', { exact:true }).fill('Review confirms the referenced change.')
    await risk.getByRole('button', { name:'保存风险复核' }).click()
    await reviewer.getByRole('region', { name:'审批步骤' }).getByText(/CONFIRM/).waitFor()
  }
  await reviewer.getByRole('button', { name:'提交决定' }).click()
  await summary.getByText(/已批准/).waitFor()
  await developer.getByRole('region', { name:'实时审批记录' }).getByText(/WORKFLOW_RESUMED/).waitFor({ timeout:15000 })
  if (process.argv[3]) await developer.screenshot({ path:process.argv[3] })
  await developer.getByRole('navigation', { name:'审批中心' }).getByRole('button', { name:'通知', exact:true }).click()
  await developer.getByRole('region', { name:'通知' }).getByText(/APPROVAL_APPROVED/).first().waitFor()
  const auditor = await pageFor('auditor')
  await auditor.getByRole('button', { name:'审计日志', exact:true }).click()
  await auditor.getByRole('button', { name:'验证审计完整性' }).click()
  await auditor.getByText(/完整性验证通过/).waitFor()
  console.log('PASS Edge approval creation, human risk review, decision, SSE resume, notifications and audit')
} finally {
  await browser.close()
}
