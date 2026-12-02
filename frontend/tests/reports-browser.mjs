import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { chromium } from 'playwright-core'
import { frontendOrigin, localConfig } from '../local-config.js'

const qa=JSON.parse(await readFile(process.argv[2],'utf8'))
const browser=await chromium.launch({channel:'msedge'})
const base=frontendOrigin(localConfig())
const auth={Authorization:'Bearer '+qa.token,'X-AgentGuard-Workflow-Owner':qa.owner}
try {
  const ctx=await browser.newContext({ viewport:{width:1440,height:1000},acceptDownloads:true })
  const page=await ctx.newPage()
  await page.addInitScript((owner)=>localStorage.setItem('agentguard-workflow-owner',owner),qa.owner)
  await page.goto(base+'/reports')
  await page.getByLabel('审批凭据').fill(qa.token)
  await page.getByRole('button',{name:'登录报告中心'}).click()
  await page.getByRole('button',{name:'生成报告',exact:true}).click()
  await page.getByLabel('报告数据来源').selectOption(String(qa.comparison))
  await page.getByLabel('风险报告',{exact:true}).selectOption(qa.risk)
  await page.getByLabel('测试计划',{exact:true}).selectOption(qa.plan)
  const request=page.waitForResponse((reply)=>reply.request().method()==='POST' && reply.url().endsWith('/reports/generate'))
  await page.getByRole('button',{name:'创建报告任务'}).click()
  assert.equal((await request).status(),202)
  const detail=page.getByRole('article',{name:'报告内容'})
  await detail.getByRole('heading',{name:'综合分析报告',exact:true}).waitFor()
  const reportId=new URL(page.url()).searchParams.get('report')
  assert.ok(reportId)
  const saved=await page.request.get(base+'/api/v1/reports/'+reportId+'/content',{headers:auth})
  const snapshot=(await saved.json()).snapshot
  const workflow=snapshot.sections.find((section)=>section.kind==='workflow').data
  assert.ok(workflow.graph.nodes.length && workflow.events.length)
  assert.ok(workflow.graph.nodes.some((node)=>node.active))
  await detail.getByRole('button',{name:'Agent 工作流',exact:true}).click()
  await detail.getByRole('img',{name:'工作流拓扑'}).waitFor()
  await detail.getByText('工作流事件时间线',{exact:true}).click()
  await detail.getByText(workflow.events[0].message,{exact:false}).first().waitFor()
  const projectId=snapshot.scope.project_id
  const sourceResponse=await page.request.get(base+'/api/v1/reports/sources',{
    headers:auth,params:{project_id:projectId},
  })
  assert.equal(sourceResponse.status(),200)
  const sources=await sourceResponse.json()
  const dependency=sources.dependency_analysis.find((item)=>item.comparison_id===qa.comparison)
  const repair=sources.remediation_report.find((item)=>item.comparison_id===qa.comparison)
  assert.ok(dependency && repair)
  let repairReportId
  for (const [reportType, sourceId, sections] of [
    ['CHANGE_ANALYSIS',String(qa.comparison),['git','ast']],
    ['DEPENDENCY_IMPACT',dependency.id,['dependency']],
    ['RISK_ASSESSMENT',qa.risk,['risk']],
    ['TEST_PLAN',qa.plan,['test_plan']],
    ['REMEDIATION_VERIFICATION',repair.id,['remediation']],
  ]) {
    const queued=await page.request.post(base+'/api/v1/reports/generate',{
      headers:auth,data:{project_id:projectId,report_type:reportType,source_id:sourceId},
    })
    assert.equal(queued.status(),202)
    const {task_id}=await queued.json()
    let task
    const taskPath=base+'/api/v1/tasks/'+task_id
    for (let attempt=0;attempt<80;attempt++) {
      task=await (await page.request.get(taskPath,{headers:auth})).json()
      if (task.status==='COMPLETED') break
      assert.ok(['QUEUED','PENDING','RUNNING','RETRYING'].includes(task.status),task.status)
      await new Promise((resolve)=>setTimeout(resolve,200))
    }
    assert.equal(task.status,'COMPLETED')
    const content=await page.request.get(base+'/api/v1/reports/'+task.result.id+'/content',{headers:auth})
    assert.equal(content.status(),200)
    const data=await content.json()
    for (const kind of sections) assert.ok(data.snapshot.sections.some((row)=>row.kind===kind && row.source_id))
    if (reportType==='REMEDIATION_VERIFICATION') repairReportId=task.result.id
  }
  await detail.getByRole('button',{name:'风险与证据',exact:true}).click()
  await detail.getByRole('img',{name:'证据关系图'}).waitFor()
  const risk=snapshot.sections.find((section)=>section.kind==='risk').data
  const evidenceIds=new Set(risk.evidence.map((item)=>item.evidence_id))
  const finding=risk.findings.find((item)=>item.evidence_refs.some((id)=>evidenceIds.has(id)))
  assert.ok(finding)
  const evidence=finding.evidence_refs.find((id)=>evidenceIds.has(id))
  await detail.locator('summary').filter({hasText:finding.title}).first().click()
  await detail.getByRole('button',{name:evidence,exact:true}).first().click()
  await detail.locator('.report-evidence').getByText(evidence,{exact:false}).waitFor()
  await detail.getByRole('button',{name:'依赖影响',exact:true}).click()
  await detail.getByRole('img',{name:'依赖关系图'}).waitFor()
  const graph=snapshot.sections.find((section)=>section.kind==='dependency').data.graph
  assert.ok(graph.edges.length)
  const edge=graph.edges[0]
  await detail.getByLabel('路径起点',{exact:true}).selectOption(edge.source)
  await detail.getByLabel('路径终点',{exact:true}).selectOption(edge.target)
  await detail.getByText('已高亮当前报告中的路径').waitFor()
  await detail.getByRole('button',{name:'测试状态',exact:true}).click()
  await detail.getByText('暂无可计算的测试通过率').waitFor()
  await detail.getByRole('img',{name:'测试状态统计'}).waitFor()
  const versionSelect=detail.getByLabel('报告版本')
  const earlier=await versionSelect.locator('option').evaluateAll(
    (options,current)=>options.find((option)=>option.value!==current)?.value,reportId,
  )
  if (earlier) {
    await versionSelect.selectOption(earlier)
    await page.waitForURL((url)=>url.searchParams.get('report')===earlier)
    await versionSelect.selectOption(reportId)
    await page.waitForURL((url)=>url.searchParams.get('report')===reportId)
  }
  const pending=page.waitForEvent('download')
  await detail.getByRole('button',{name:'导出 HTML',exact:true}).click()
  assert.match((await pending).suggestedFilename(),/\.html$/)
  const catalog=await page.request.get(base+'/api/v1/reports/'+reportId+'/artifacts',{headers:auth})
  assert.equal((await catalog.json()).items[0].format,'html')
  await detail.getByRole('link',{name:'项目概览',exact:true}).click()
  await page.getByRole('heading',{name:'项目分析概览',exact:true}).waitFor()
  await page.getByRole('img',{name:'风险等级分布'}).waitFor()
  await page.getByRole('img',{name:'风险评分趋势'}).waitFor()
  await page.getByText('无结果',{exact:true}).waitFor()
  if (process.argv[3]) await page.screenshot({path:process.argv[3],fullPage:true})
  await page.goto(base+'/dashboard')
  await page.getByRole('heading',{name:'全局分析概览',exact:true}).waitFor()
  await page.getByRole('img',{name:'风险评分趋势'}).waitFor()
  await page.goto(base+'/testing')
  await page.getByRole('heading',{name:'测试计划与报告',exact:true}).waitFor()
  await page.getByRole('button',{name:'生成报告',exact:true}).click()
  const typeSelect=page.locator('form').getByText('报告类型',{exact:false}).locator('select')
  await typeSelect.selectOption('TEST_EXECUTION')
  await page.getByLabel('报告数据来源').selectOption(qa.plan)
  await page.getByRole('button',{name:'创建报告任务'}).click()
  await detail.getByText('暂无可计算的测试通过率').waitFor()
  await detail.getByRole('img',{name:'测试状态统计'}).waitFor()
  await page.goto(base+'/reports?report='+repairReportId)
  await detail.getByRole('img',{name:'修复前后评分'}).waitFor()
  await page.goto(base+'/reports?project='+projectId+'&comparison='+qa.comparison+'&report='+reportId)
  await detail.getByRole('heading',{name:'综合分析报告',exact:true}).waitFor()
  assert.equal(await page.getByLabel('目标提交',{exact:false}).inputValue(),String(qa.comparison))
  const changedFiles=snapshot.sections.find((section)=>section.kind==='git').data.files
  const linked=risk.evidence.find((item)=>item.commit_sha===snapshot.scope.target_commit &&
    item.file_path && changedFiles.some((file)=>file.new_path===item.file_path) &&
    risk.findings.some((row)=>row.evidence_refs.includes(item.evidence_id)))
  assert.ok(linked)
  const changed=changedFiles.find((file)=>file.new_path===linked.file_path)
  const findingSection=detail.locator('details').filter({
    has:page.locator('button').filter({hasText:linked.evidence_id}),
  }).first()
  await findingSection.locator('summary').click()
  await findingSection.getByRole('button',{name:linked.evidence_id,exact:true}).click()
  await detail.getByRole('link',{name:'查看对应 Git 差异'}).click()
  await page.waitForURL((url)=>url.pathname==='/changes/'+qa.comparison && url.searchParams.get('file')===String(changed.id))
  await page.getByRole('heading',{name:linked.file_path,exact:true}).waitFor()
  await page.locator('.status-tag[data-state="completed"]').first().waitFor()
  await page.getByRole('link',{name:'当前项目'}).waitFor()
  await page.getByRole('menuitem',{name:'Agent 工作流',exact:true}).click()
  await page.waitForURL((url)=>url.pathname==='/agents' && url.searchParams.get('comparison')===String(qa.comparison))
  await page.locator('select[aria-label="Git 比较"] option:checked')
    .filter({hasText: new RegExp('^#'+qa.comparison+'\\b')}).waitFor({state:'attached'})
  await page.getByRole('menuitem',{name:'测试管理',exact:true}).click()
  await page.getByRole('button',{name:'生成独立测试计划'}).click()
  await page.waitForURL((url)=>url.pathname==='/tasks' && url.searchParams.get('create')==='test-plan')
  await page.getByLabel('Git 比较 ID').waitFor()
  assert.equal(await page.getByLabel('Git 比较 ID').inputValue(),String(qa.comparison))
  let releaseListing
  const waitListing=new Promise((resolve)=>{ releaseListing=resolve })
  const listEndpoint=/\/api\/v1\/reports\?/
  const loadedListing=page.waitForResponse(listEndpoint)
  await page.route(listEndpoint,async (route)=>{
    await waitListing
    await route.continue()
  })
  await page.goto(base+'/reports?report=00000000-0000-0000-0000-000000000000')
  await page.getByText('正在读取报告…',{exact:true}).waitFor()
  releaseListing()
  assert.equal((await loadedListing).status(),200)
  await page.unroute(listEndpoint)
  await page.getByText('报告来源不存在或不在授权范围内。').waitFor()
  await page.getByLabel('搜索报告').fill('不存在的来源或版本')
  await page.getByRole('button',{name:'搜索',exact:true}).click()
  await page.getByText('当前范围暂无统一报告').waitFor()
  console.log('PASS Edge report creation, graphs, evidence, versions, HTML download, dashboards, shared context, loading/empty/error')
} finally {
  await browser.close()
}
