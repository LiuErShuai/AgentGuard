import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { chromium } from 'playwright-core'
import { frontendOrigin, localConfig } from '../local-config.js'

const fixture = JSON.parse(await readFile(process.argv[2], 'utf8'))
const origin = frontendOrigin(localConfig())
const api = origin + '/api/v1'
const browser = await chromium.launch({ channel: 'msedge' })
const reviewer = 'qa-review'
const dev = 'qa-dev'
const useModel = process.env.AGENTGUARD_BROWSER_LOCAL_ONLY !== '1'
const headers = (user) => ({
  Authorization: 'Bearer ' + fixture.tokens[user],
  'X-AgentGuard-Workflow-Owner': fixture.owner,
})

async function pageFor(user, path) {
  const context = await browser.newContext({ viewport:{ width:1440, height:1040 }, acceptDownloads:true })
  await context.addInitScript(({ owner, token }) => {
    localStorage.setItem('agentguard-workflow-owner', owner)
    sessionStorage.setItem('agentguard-approval-session', token)
  }, { owner:fixture.owner, token:fixture.tokens[user] })
  const page = await context.newPage()
  await page.goto(origin + path)
  return page
}

async function send(page, user, path, body) {
  const result = await page.request.post(api + path, { headers:headers(user), ...(body ? { data:body } : {}) })
  assert.ok(result.ok(), path + ' ' + (await result.text()))
  return result.json()
}

async function submit(page, name, suffix) {
  const ready = page.waitForResponse((response) => response.request().method() === 'POST' && response.url().endsWith(suffix),
    { timeout:120_000 })
  await page.getByRole('button', { name, exact:true }).click()
  const result = await ready
  return { status:result.status(), data:await result.json() }
}

function ok(result) {
  assert.ok(result.status >= 200 && result.status < 300, JSON.stringify(result.data))
  return result.data
}

async function approveInBrowser(page, stage) {
  const approval = ok(await submit(page, stage, '/approvals'))
  const user = await pageFor(reviewer, '/approvals?approval=' + approval.id)
  await user.getByRole('heading', { name:'修复授权快照 · ' + approval.operation.replace('REMEDIATION_', '') }).waitFor()
  if (approval.operation === 'REMEDIATION_PATCH') {
    await user.getByText('diff --git', { exact:false }).waitFor()
  }
  ok(await submit(user, '提交决定', '/decisions'))
  await send(page, dev, '/approvals/' + approval.id + '/resume')
  await user.close()
  return approval
}

try {
  const page = await pageFor(dev, '/remediations')
  await page.getByRole('heading', { name:'代码修复与验证' }).waitFor()
  const original = await send(page, dev, '/approvals', {
    report_id:fixture.report, operation:'AUTHORIZE_FUTURE_VALIDATION', reviewers:[reviewer],
  })
  for (const user of [reviewer, 'qa-review-two'].slice(0, original.policy.required_approvals)) {
    await send(page, user, '/approvals/' + original.id + '/decisions', { decision:'APPROVE' })
  }
  await send(page, dev, '/approvals/' + original.id + '/resume')
  await page.getByLabel('原审批 ID').fill(original.id)
  await page.getByRole('button', { name:'读取风险发现' }).click()
  const selected = await page.request.get(api + '/approvals/' + original.id, { headers:headers(dev) })
  const snapshot = (await selected.json()).snapshot
  const finding = snapshot.findings.find((item) => item.finding_id === fixture.finding)
  await page.getByText(finding.title, { exact:true }).first().click()
  const task = ok(await submit(page, '创建任务', '/remediations'))
  const path = '/remediations/' + task.id
  if (useModel) await page.getByText('同意向模型发送任务的限定证据和历史源码', { exact:true }).click()
  const aiPlan = useModel ? await submit(page, 'AI 生成计划', '/plans/generate') : null
  if (aiPlan) console.log('Live AI plan:', aiPlan.status, aiPlan.data.code || aiPlan.data.payload?.strategy)
  if (aiPlan?.status !== 200 || aiPlan.data.payload.strategy === 'MANUAL_REVIEW') {
    ok(await submit(page, '建立本地计划', '/plans'))
  }
  await approveInBrowser(page, '申请计划审批')
  const aiPatch = useModel ? await submit(page, 'AI 生成补丁', '/patches/generate') : null
  if (aiPatch) console.log('Live AI patch:', aiPatch.status, aiPatch.data.message || ('validated v' + aiPatch.data.version))
  if (aiPatch?.status !== 200) {
    await page.getByLabel('Unified Diff', { exact:true }).fill([
      'diff --git a/app/services/order.py b/app/services/order.py',
      '--- a/app/services/order.py', '+++ b/app/services/order.py', '@@ -1,3 +1,4 @@',
      ' class OrderService:',
      '     def create_order(self, user_id: int, amount: int, note: str = ""):',
      '+        """Create an order using the given amount and optional note."""',
      '         return {"user_id": user_id, "amount": amount, "note": note}', '',
    ].join('\n'))
    ok(await submit(page, '校验并保存补丁', '/patches'))
  }
  await page.getByLabel('统一差异').waitFor()
  const aiReview = useModel ? await submit(page, 'AI 辅助审查', '/patches/review/generate') : null
  if (aiReview) console.log('Live AI review:', aiReview.status, aiReview.data.code || aiReview.data.payload?.disposition)
  if (aiReview?.status !== 200 || aiReview.data.payload.disposition === 'NEEDS_CHANGES') {
    await page.getByLabel('补丁审查意见').fill('已复核精确补丁及静态验证范围。')
    ok(await submit(page, '保存提交说明', '/patches/review'))
  }
  const plan = ok(await submit(page, '保存静态验证范围', '/test-plans'))
  assert.equal(plan.payload.mode, 'LOCAL_STATIC')
  await approveInBrowser(page, '申请补丁审批')
  ok(await submit(page, '应用到隔离工作区', '/apply'))
  const result = ok(await submit(page, '运行静态验证并生成报告', '/reassess'))
  assert.equal(result.payload.status, 'PARTIALLY_VERIFIED')
  assert.equal(result.payload.execution.status, 'NOT_RUN')
  assert.deepEqual(result.payload.execution.results, [])
  await page.getByText('项目测试未运行', { exact:true }).waitFor()
  assert.equal(result.payload.risk_comparison.scope, 'PATCH_FILES_WITH_HISTORICAL_BASELINE')
  await page.getByText('REPORT_CREATED', { exact:false }).first().waitFor()
  const download = page.waitForEvent('download')
  await page.getByRole('button', { name:'JSON', exact:true }).click()
  assert.match((await download).suggestedFilename(), /remediation-.*\.json$/)
  await approveInBrowser(page, '申请最终审查')
  ok(await submit(page, '记录最终审查', '/finish'))
  await page.getByText('FINAL_APPROVED', { exact:true }).first().waitFor()
  if (process.argv[3]) await page.screenshot({ path:process.argv[3], fullPage:true })
  console.log('PASS Edge source report, plan, patch approval, isolated worktree, local static verification and report download')
} finally {
  await browser.close()
}
