import assert from 'node:assert/strict'
import { chromium } from 'playwright-core'
import { frontendOrigin, localConfig } from '../local-config.js'

const mode = process.argv[2]
const fixture = JSON.parse(process.env.AGENTGUARD_DEPENDENCY_FIXTURE || '{}')
assert.ok(['create', 'after-restart'].includes(mode) && fixture.root && fixture.target && fixture.base,
  'Use create|after-restart with a disposable SQLite database and AGENTGUARD_DEPENDENCY_FIXTURE.')
const config = localConfig()
const origin = frontendOrigin(config)
const api = origin + config.apiPrefix
const projectName = 'Phase 06 依赖验收'
const browser = await chromium.launch({ channel: 'msedge' })
const page = await browser.newPage({ viewport: { width: 1480, height: 1100 } })
page.setDefaultTimeout(14_000)
const errors = []
page.on('pageerror', (error) => errors.push(error.message))
const region = (name) => page.getByRole('region', { name, exact: true })
const button = (name, context = page) => context.getByRole('button', { name, exact: true })
const text = (name, context = page) => context.getByText(name, { exact: true })
const graph = region('关系图')
const detail = region('关系详情')
const impact = region('静态依赖影响范围')
const tabs = page.getByRole('navigation', { name: '依赖分析视图' })

async function openList(prefix) {
  const summary = graph.locator('summary').filter({ hasText: prefix })
  if (await summary.locator('..').getAttribute('open') === null) await summary.click()
}

async function pick(node) {
  await openList('节点列表')
  await button(node, graph).click()
  await text('节点详情', detail).waitFor()
}

async function setGraph(kind, relation, status = '') {
  await graph.getByLabel('节点类型').selectOption(kind)
  await graph.getByLabel('关系类型').selectOption(relation)
  await graph.getByLabel('解析状态').selectOption(status)
  const reply = page.waitForResponse((response) => new URL(response.url()).pathname.endsWith('/graph'))
  await button('筛选关系图', graph).click()
  assert.equal((await reply).status(), 200)
  await graph.getByRole('img', { name: '依赖关系图' }).waitFor()
}

async function verifyHistory() {
  await page.goto(`${origin}/dashboard`)
  const latest = region('最近依赖分析')
  await text('已保存 1 条依赖分析', latest).waitFor()
  await latest.getByText(/关系 · 1 组循环导入/).waitFor()
  await latest.getByRole('link', { name: projectName, exact: true }).click()
  await graph.getByRole('img', { name: '依赖关系图' }).waitFor()
  await button('影响范围', tabs).click()
  await impact.getByText(/变更节点（2）/).waitFor()
  await impact.getByText(/handle_request · 传递影响 · 深度 3/).waitFor()
  await text('影响分析历史（3）', impact).click()
  await impact.getByRole('button', { name: /^传递影响 #/ }).click()
  await impact.getByText(/save_order · 直接影响 · 深度 1/).waitFor()
}

try {
  if (mode === 'create') {
    await page.goto(`${origin}/projects`)
    await button('新增项目').click()
    const dialog = page.getByRole('dialog')
    await dialog.getByRole('textbox', { name: '项目名称' }).fill(projectName)
    await dialog.getByRole('textbox', { name: '本地 Git 仓库路径' }).fill(fixture.root)
    await button('保存项目', dialog).click()
    await page.getByRole('link', { name: projectName, exact: true }).click()
    await page.waitForURL(/\/projects\/\d+$/)
    const project = page.url().split('/').at(-1)
    // Record the root snapshot via real Phase 04/05 endpoints so later analysis can reuse unchanged Blobs.
    const baseline = await page.request.post(`${api}/projects/${project}/comparisons`, {
      data: { compare_mode: 'parent', target_commit: fixture.base },
    })
    assert.equal(baseline.status(), 201, await baseline.text())
    const initial = await page.request.post(`${api}/comparisons/${(await baseline.json()).comparison_id}/structure-analyses`)
    assert.equal(initial.status(), 201, await initial.text())
    await page.getByRole('link', { name: 'Git 提交历史' }).click()
    await button('change total').click()
    await text(fixture.target, region('提交详情')).waitFor()
    await button('分析此次提交', region('提交详情')).click()
    await button('开始比较').click()
    await page.waitForURL(/\/changes\/\d+$/)
    const comparison = page.url().split('/').at(-1)
    await page.locator('.diff-addition code').filter({ hasText: '1.2' }).waitFor()
    await button('开始代码结构分析', region('代码结构分析')).click()
    await page.waitForURL(/\/structures\/\d+(?:\?file=\d+)?$/)
    await button('开始依赖分析', region('依赖分析')).click()
    await page.waitForURL(/\/dependencies\/\d+$/)
    await graph.getByRole('img', { name: '依赖关系图' }).waitFor()
    await openList('关系列表')
    await button('导入 · service.py:1', graph).click()
    await text('from repository import save_order', detail).waitFor()
    await pick('controller')
    await text('controller.py', detail).waitFor()
    if (process.env.AGENTGUARD_SCREENSHOT) await page.screenshot({ path: process.env.AGENTGUARD_SCREENSHOT })
    await button('展开文件内符号', detail).click()
    await graph.getByRole('img', { name: '依赖关系图' }).waitFor()
    await openList('节点列表')
    await button('handle_request', graph).waitFor()
    await graph.getByLabel('文件路径').fill('')
    await setGraph('function', 'CALL')
    await pick('create_order')
    await button('直接使用方', detail).click()
    await button('handle_request', detail).waitFor()
    await button('直接依赖', detail).click()
    await button('save_order', detail).waitFor()
    await pick('calculate_total')
    await button('分析直接影响', detail).click()
    await impact.getByText(/save_order · 直接影响 · 深度 1/).waitFor()
    await impact.getByText(/experimental · 候选影响 · 深度 1/).waitFor()
    await button('关系图', tabs).click()
    await pick('calculate_total')
    await button('分析传递影响', detail).click()
    await impact.getByText(/handle_request · 传递影响 · 深度 3/).waitFor()
    await button('依赖路径', tabs).click()
    const path = region('依赖路径')
    await path.getByLabel('起点', { exact: true }).selectOption({ label: 'handle_request · controller.py' })
    await path.getByLabel('终点', { exact: true }).selectOption({ label: 'calculate_total · utils.py' })
    await path.getByLabel('路径关系').selectOption('CALL')
    await button('查询路径', path).click()
    await text('handle_request → create_order → save_order → calculate_total', path).waitFor()
    await button('循环依赖', tabs).click()
    const cycles = region('循环依赖')
    await text('模块循环导入 · 已解析', cycles).waitFor()
    await text('符号循环调用 · 候选', cycles).waitFor()
    await text('from module_b import process_b', cycles).waitFor()
    await button('关系图', tabs).click()
    await setGraph('function', 'CALL', 'unresolved')
    await openList('关系列表')
    await graph.getByText('未解析', { exact: true }).last().waitFor()
    await page.goto(`${origin}/changes/${comparison}`)
    await region('依赖分析').getByRole('link', { name: '查看依赖图' }).waitFor()
    await verifyHistory()
    console.log('PASS Edge dependency graph, node and edge details, filters, impact depths, paths, cycles, certainty and history')
  } else {
    await verifyHistory()
    const history = await page.request.get(`${api}/dependency-analyses`)
    assert.equal(history.status(), 200)
    const rows = await history.json()
    assert.equal(rows.total, 1)
    assert.equal(rows.items[0].commit_sha, fixture.target)
    console.log('PASS Edge rebuilt graph and restored saved impacts after restart')
  }
  assert.deepEqual(errors, [])
} finally {
  await browser.close()
}
