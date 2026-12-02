import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { chromium } from 'playwright-core'
import { frontendOrigin, localConfig } from '../local-config.js'

const fixture = JSON.parse(await readFile(process.argv[2], 'utf8'))
const origin = frontendOrigin(localConfig())
const api = origin + '/api/v1'
const browser = await chromium.launch({ channel: 'msedge' })
const headers = (actor = 'qa-dev') => ({
  Authorization: 'Bearer ' + fixture.tokens[actor],
  'X-AgentGuard-Workflow-Owner': fixture.owner,
})

try {
  const context = await browser.newContext({ viewport:{ width:1440,height:1000 } })
  const page = await context.newPage()
  await page.addInitScript((owner) => localStorage.setItem('agentguard-workflow-owner', owner), fixture.owner)

  async function get(path, options = {}) {
    const response = await page.request.get(api + path, { headers:headers(), ...options })
    assert.ok(response.ok(), await response.text())
    return response
  }

  async function post(path, data, actor) {
    const response = await page.request.post(api + path, { headers:headers(actor), data })
    assert.ok(response.ok(), await response.text())
    return response.json()
  }

  async function wait(task, statuses, milliseconds = 20_000) {
    const deadline = Date.now() + milliseconds
    let row
    do {
      row = await (await get('/tasks/' + task.task_id)).json()
      if (statuses.includes(row.status)) return row
      if (['FAILED','BLOCKED','CANCELLED','TIMEOUT'].includes(row.status)) break
      await new Promise((resolve) => setTimeout(resolve, 350))
    } while (Date.now() < deadline)
    throw new Error('Unexpected task state ' + JSON.stringify(row))
  }

  const make = (type, parameters, extra = {}) => post('/tasks', {
    task_type:type, project_id:fixture.project_id, parameters, ...extra,
  })

  await page.goto(origin + '/tasks')
  await page.getByLabel('审批凭据').fill(fixture.tokens['qa-dev'])
  await page.getByRole('button', { name:'登录任务中心' }).click()
  await page.getByRole('button', { name:'新建任务' }).click()
  await page.getByLabel('Git 比较 ID').fill(String(fixture.comparison_id))
  const responsePromise = page.waitForResponse((response) => response.request().method() === 'POST' && response.url().endsWith('/tasks'))
  await page.getByRole('button', { name:'提交任务' }).click()
  const response = await responsePromise
  assert.equal(response.status(), 202)
  const ast = await response.json()
  const analyzed = await wait(ast, ['COMPLETED','PARTIAL'])
  assert.equal(analyzed.result.kind, 'structure')
  const detail = page.getByRole('region', { name:'任务详情' })
  await detail.getByRole('link', { name:'查看业务结果' }).waitFor()
  await detail.getByText(/AST_FILES/).first().waitFor()
  await page.getByLabel('分析任务状态').click()
  await page.getByRole('link', { name:'打开任务中心' }).waitFor()
  const events = (await (await get('/tasks/' + ast.task_id + '/events')).json()).items
  const cursor = events.at(-2).event_id
  const resumed = await get('/tasks/' + ast.task_id + '/stream?once=true', {
    headers:{ ...headers(), 'Last-Event-ID':String(cursor) },
  })
  assert.match(await resumed.text(), new RegExp('id: ' + events.at(-1).event_id + '\\b'))
  const plan = await make('TEST_PLAN_GENERATION', { comparison_id: fixture.comparison_id }, {
    parent_task_id:ast.task_id, dependencies:[{ task_id:ast.task_id, required:analyzed.status === 'COMPLETED' }],
  })
  await wait(plan, ['COMPLETED','PARTIAL'])
  const testPlan = await (await get('/tasks/' + plan.task_id + '/test-plan')).json()
  assert.ok(testPlan.items.every((item) => item.status === 'NOT_RUN' && item.actual_result === null))
  const source = await post('/approvals', {
    report_id:fixture.report_id, operation:'AUTHORIZE_FUTURE_VALIDATION', reviewers:['qa-review'],
  })
  const approval = await make('APPROVAL_WORKFLOW', { resource_id:source.id })
  await wait(approval, ['WAITING_APPROVAL'])
  const resources = await (await get('/tasks/resources')).json()
  assert.ok(resources.waiting_approval >= 1)
  await post('/approvals/' + source.id + '/decisions', { decision:'APPROVE' }, 'qa-review')
  await post('/approvals/' + source.id + '/resume')
  assert.equal((await wait(approval, ['COMPLETED'])).result.business_status, 'APPROVED')
  if (process.argv[3]) await page.screenshot({ path:process.argv[3], fullPage:true })
  console.log('PASS Edge AST dispatch, live task detail, history, SSE replay, test plan, and native approval resume')
  if (process.env.AGENTGUARD_TASKS_REAL_MODEL === '1') {
    const created = await make('AGENT_WORKFLOW', {
      project_id:fixture.project_id, comparison_id:fixture.comparison_id,
      structure_analysis_id:Number(analyzed.result.id),
      question:'分析此合成订单仓库的公开接口变更并给出待验证的回归点。',
      agents:['change_analysis','code_structure','test_impact'],
      allow_external_context:true, pause_for_review:false,
    })
    const run = await wait(created, ['COMPLETED','PARTIAL'], 180_000)
    const risk = await make('RISK_ASSESSMENT', { workflow_run_id:run.result.id })
    const scored = await wait(risk, ['COMPLETED','PARTIAL'])
    const report = await make('REPORT_GENERATION', { assessment_id:scored.result.id })
    await wait(report, ['COMPLETED'])
    console.log('PASS actual DeepSeek Agent workflow, risk evaluation and report generation')
  }
} finally {
  await browser.close()
}
