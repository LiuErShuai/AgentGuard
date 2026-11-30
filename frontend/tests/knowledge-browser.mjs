import assert from 'node:assert/strict'
import { chromium } from 'playwright-core'
import { frontendOrigin, localConfig } from '../local-config.js'

const mode = process.argv[2]
const fixture = JSON.parse(process.env.AGENTGUARD_KNOWLEDGE_FIXTURE || '{}')
assert.ok(['create', 'after-restart'].includes(mode) && fixture.root && fixture.target && fixture.base)
const config = localConfig()
const origin = frontendOrigin(config)
const api = origin + config.apiPrefix
const project = 'Phase 07 知识库验收'
const knowledge = '订单服务知识库'
const orderPath = 'app/services/order.py'
const browser = await chromium.launch({ channel: 'msedge' })
const page = await browser.newPage({ viewport: { width: 1460, height: 1050 } })
page.setDefaultTimeout(20_000)
const errors = []
page.on('pageerror', (error) => errors.push(error.message))
const region = (name) => page.getByRole('region', { name, exact: true })
const button = (name, within = page) => within.getByRole('button', { name, exact: true })
const text = (value, within = page) => within.getByText(value, { exact: true })
let resource

async function choose(sha) {
  const picker = region('索引提交')
  await picker.getByLabel('索引提交', { exact: true }).fill(sha)
  await button('读取提交', picker).click()
  await picker.locator('.git-version-result').getByText(sha.slice(0, 12), { exact: true }).waitFor()
}

async function start(name, sha, expected) {
  const action = page.waitForResponse((response) => response.request().method() === 'POST'
    && /\/(index|rebuild)$/.test(new URL(response.url()).pathname))
  await button(name, region('提交索引')).click()
  const response = await action
  assert.equal(response.status(), 202, await response.text())
  const job = await response.json()
  assert.equal(job.commit_sha, sha)
  const status = page.waitForResponse(async (reply) => {
    if (!reply.url().endsWith(`/knowledge-index-jobs/${job.id}`) || !reply.ok()) return false
    const task = await reply.json()
    return !['pending', 'running'].includes(task.status)
  })
  const finished = await (await status).json()
  assert.equal(finished.status, expected, JSON.stringify(finished))
  await text({ completed: '已完成', partial: '部分完成' }[expected], region('索引进度')).waitFor()
  await text(sha, region('索引进度')).waitFor()
  return finished
}

async function showSearch() {
  await button('知识检索', page.getByRole('navigation', { name: '知识库视图' })).click()
  return region('知识检索')
}

async function findOrder(sha, updated, view) {
  await view.getByRole('textbox', { name: '查询问题' }).fill('Where does OrderService create_order handle the amount?')
  await view.getByLabel('检索提交').selectOption(sha)
  await view.getByLabel('Top-K', { exact: true }).fill('1')
  await view.getByLabel('文档类型', { exact: true }).selectOption('source_code')
  await view.getByLabel('语言', { exact: true }).selectOption('python')
  const hit = page.waitForResponse((response) => response.request().method() === 'POST' && response.url().endsWith('/search'))
  await button('检索', view).click()
  const response = await hit
  assert.equal(response.status(), 200, await response.text())
  const result = await response.json()
  assert.equal(result.total, 1)
  const row = result.results[0]
  assert.equal(row.symbol_name, 'OrderService.create_order')
  assert.equal(row.file_path, orderPath)
  assert.equal(row.start_line, 3)
  assert.equal(row.end_line, 7)
  assert.equal(row.commit_sha, sha)
  assert.equal(row.content.includes('amount * 2'), updated)
  assert.equal(result.context.items[0].evidence_id, row.evidence_id)
  const results = region('检索结果')
  await text('OrderService.create_order', results).waitFor()
  await button('查看来源位置', results).click()
  const source = region('来源位置')
  await text(sha, source).waitFor()
  await text(`${orderPath} · L3–7`, source).waitFor()
  return row
}

try {
  if (mode === 'create') {
    await page.goto(`${origin}/projects`)
    await button('新增项目').click()
    const dialog = page.getByRole('dialog')
    await dialog.getByRole('textbox', { name: '项目名称' }).fill(project)
    await dialog.getByRole('textbox', { name: '本地 Git 仓库路径' }).fill(fixture.root)
    await button('保存项目', dialog).click()
    await page.getByRole('link', { name: project, exact: true }).waitFor()
    await page.goto(`${origin}/knowledge`)
    await page.getByLabel('关联项目').selectOption({ label: project })
    await page.getByRole('textbox', { name: '知识库名称', exact: true }).fill(knowledge)
    await button('创建知识库').click()
    await page.waitForURL(/\/knowledge\/\d+$/)
    resource = `${api}/knowledge-bases/${page.url().split('/').at(-1)}`
    await button('编辑', region('知识库详情')).click()
    const form = page.getByRole('form', { name: '编辑知识库' })
    await form.getByRole('textbox', { name: '说明' }).fill('订单仓库的历史索引')
    await button('保存', form).click()
    await text('订单仓库的历史索引').waitFor()
    await choose(fixture.base)
    const job = await start('开始索引', fixture.base, 'partial')
    assert.ok(job.embedded_chunks > 0 && job.failed_documents === 0)
    const progress = region('索引进度')
    await text('失败或跳过文件（1）', progress).click()
    await text('docs/unsafe.md', progress).waitFor()
    const docs = region('索引文档')
    await button('README.md', docs).click()
    await text('README.md', region('文档详情')).waitFor()
    const body = await page.request.get(resource + '/statistics')
    const stats = await body.json()
    assert.ok(stats.consistent && stats.vectors > 0 && stats.vectors === stats.chunks)
    const search = await showSearch()
    await findOrder(fixture.base, false, search)
    if (process.env.AGENTGUARD_SCREENSHOT) await page.screenshot({ path: process.env.AGENTGUARD_SCREENSHOT })
    await search.getByLabel('文档类型', { exact: true }).selectOption('documentation')
    await search.getByLabel('语言', { exact: true }).selectOption('markdown')
    await search.getByRole('textbox', { name: '查询问题' }).fill('Architecture OrderService order creation')
    await button('检索', search).click()
    await region('检索结果').getByText(/Architecture/).first().waitFor()
    console.log('PASS Edge project, knowledge base, commit selection, real ONNX indexing, safety issue, Markdown, method evidence')
  } else {
    await page.goto(`${origin}/knowledge`)
    const history = region('知识库列表')
    await history.getByRole('link', { name: knowledge }).click()
    await page.waitForURL(/\/knowledge\/\d+$/)
    resource = `${api}/knowledge-bases/${page.url().split('/').at(-1)}`
    let search = await showSearch()
    const old = await findOrder(fixture.base, false, search)
    const nav = page.getByRole('navigation', { name: '知识库视图' })
    await button('文档与索引', nav).click()
    await choose(fixture.target)
    const next = await start('开始索引', fixture.target, 'partial')
    assert.ok(next.embedded_chunks > 0 && next.reused_chunks > 0)
    search = await showSearch()
    const newer = await findOrder(fixture.target, true, search)
    assert.notEqual(old.evidence_id, newer.evidence_id)
    await findOrder(fixture.base, false, search)
    await button('文档与索引', nav).click()
    const docs = region('索引文档')
    await choose(fixture.target)
    const rebuilt = await start('重建索引', fixture.target, 'partial')
    assert.ok(rebuilt.embedded_chunks > 0)
    await docs.getByLabel('文档提交').selectOption(fixture.base)
    await docs.getByRole('textbox', { name: '路径关键词' }).fill('retired.txt')
    await button('筛选文档', docs).click()
    await button('docs/retired.txt', docs).waitFor()
    await button('删除索引', docs).click()
    await button('删除', page.getByRole('dialog')).click()
    await text('当前提交没有索引文档。', docs).waitFor()
    for (const sha of [fixture.base, fixture.target]) {
      const response = await page.request.post(resource + '/search', {
        data: { query: 'old release retired instructions', commit_sha: sha, filters: { file_path: 'docs/retired.txt' }, min_similarity: -1 },
      })
      assert.equal(response.status(), 200)
      assert.equal((await response.json()).total, 0)
    }
    console.log('PASS Edge after restart, historical isolation, incremental vectors, deleted-document cleanup')
  }
  assert.deepEqual(errors, [])
} finally {
  await browser.close()
}
