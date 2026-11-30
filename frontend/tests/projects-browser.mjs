import assert from 'node:assert/strict'
import { stat } from 'node:fs/promises'
import { join } from 'node:path'
import { chromium } from 'playwright-core'
import { frontendOrigin, localConfig } from '../local-config.js'

const mode = process.argv[2]
const repository = process.env.AGENTGUARD_E2E_REPOSITORY
const expectedSha = process.env.AGENTGUARD_E2E_HEAD
assert.ok(['create', 'after-restart'].includes(mode) && repository && expectedSha,
  'Provide create|after-restart, AGENTGUARD_E2E_REPOSITORY and AGENTGUARD_E2E_HEAD for a disposable test database and test worktree.')

const origin = frontendOrigin(localConfig())
const executablePath = process.env.AGENTGUARD_BROWSER_PATH || undefined
const browser = await chromium.launch(executablePath ? { executablePath } : { channel: 'msedge' })
const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } })
page.setDefaultTimeout(10_000)
const errors = []
page.on('pageerror', (error) => errors.push(error.message))
const projectName = 'Phase 03 联调项目'
const updatedName = 'Phase 03 联调项目（已编辑）'
const dialog = page.getByRole('dialog')
const nav = (name) => page.locator('.sidebar').getByText(name, { exact: true }).click()
const button = (name, within = page) => within.getByRole('button', { name, exact: true })
const text = (value, within = page) => within.getByText(value, { exact: true }).waitFor()
const projectRow = (name) => page.getByRole('row').filter({ has: page.getByRole('link', { name, exact: true }) })
const nextResponse = (method, suffix) => page.waitForResponse((response) =>
  response.request().method() === method && new URL(response.url()).pathname.endsWith(suffix))

async function projectForm(path, name) {
  await button('新增项目').click()
  await dialog.getByRole('textbox', { name: '项目名称' }).fill(name)
  await dialog.getByRole('textbox', { name: '本地 Git 仓库路径' }).fill(path)
}

async function statistic(name, expected) {
  const metric = page.locator('.project-metrics > div').filter({ has: page.getByText(name, { exact: true }) })
  await text(String(expected), metric)
}

try {
  await page.goto(origin)
  await page.waitForURL(`${origin}/dashboard`)
  await statistic('项目总数', mode === 'create' ? 0 : 1)
  await nav('项目管理')
  await page.waitForURL(`${origin}/projects`)

  if (mode === 'create') {
    await text('尚未注册项目')
    await projectForm(join(repository, 'missing'), projectName)
    await button('验证仓库', dialog).click()
    await text('仓库路径不存在。', dialog)
    await dialog.getByRole('textbox', { name: '本地 Git 仓库路径' }).fill(join(repository, 'source'))
    assert.equal(await dialog.getByText('仓库路径不存在。', { exact: true }).count(), 0)
    await button('验证仓库', dialog).click()
    await text('仓库验证通过', dialog)
    await text(repository, dialog)
    await text(expectedSha, dialog)
    await dialog.getByRole('textbox', { name: '项目描述' }).fill('浏览器 CRUD 验收')
    const created = nextResponse('POST', '/projects')
    await button('保存项目', dialog).click()
    assert.equal((await created).status(), 201)
    await projectRow(projectName).getByRole('link', { name: '查看详情' }).click()
    await page.waitForURL(/\/projects\/\d+$/)
    await text(expectedSha, page.locator('.project-details').first())
    assert.equal(await page.locator('.sidebar li[aria-current="page"]').innerText(), '项目管理')
    await button('编辑项目').click()
    assert.equal(await dialog.getByRole('textbox', { name: '本地 Git 仓库路径' }).getAttribute('readonly'), '')
    await dialog.getByRole('textbox', { name: '项目名称' }).fill(updatedName)
    await dialog.getByRole('textbox', { name: '项目描述' }).fill('已从详情编辑')
    await button('保存项目', dialog).click()
    await page.getByRole('heading', { name: updatedName }).waitFor()
    await text('已从详情编辑')
    await button('刷新仓库状态').click()
    await text('仓库状态已刷新。')
    if (process.env.AGENTGUARD_SCREENSHOT) {
      await page.screenshot({ path: process.env.AGENTGUARD_SCREENSHOT })
    }
    await page.getByRole('link', { name: '返回项目列表' }).click()
    await projectForm(repository, '重复记录')
    const attempted = nextResponse('POST', '/projects')
    await button('保存项目', dialog).click()
    assert.equal((await attempted).status(), 409)
    await text('该 Git 仓库已注册。', dialog)
    await button('取消', dialog).click()
    await statistic('项目总数', 1)
    console.log('PASS browser registration, validation reset, detail, editing, refresh and duplicate rejection')
  } else {
    const row = projectRow(updatedName)
    await row.getByRole('link', { name: updatedName }).waitFor()
    await row.getByText('已从详情编辑', { exact: true }).waitFor()
    assert.equal(await row.locator('.table-path').getAttribute('title'), repository)
    const projectPath = await row.getByRole('link', { name: updatedName }).getAttribute('href')
    await row.getByRole('link', { name: updatedName }).click()
    await text(expectedSha, page.locator('.project-details').first())
    await page.getByRole('link', { name: '返回项目列表' }).click()
    console.log('PASS saved project and edits persisted after backend restart')

    await page.getByRole('textbox', { name: '搜索项目名称或描述' }).fill('没有匹配的工作区')
    await button('搜索').click()
    await text('没有匹配的项目')
    await page.getByRole('textbox', { name: '搜索项目名称或描述' }).fill('')
    await button('搜索').click()
    await row.waitFor()
    await page.locator('.project-filter .el-select__wrapper').click()
    await page.getByRole('option', { name: '空仓库', exact: true }).click()
    await text('没有匹配的项目')
    await page.locator('.project-filter .el-select__wrapper').click()
    await page.getByRole('option', { name: '全部状态', exact: true }).click()
    await row.waitFor()

    await button('删除', row).click()
    await text('此操作仅移除 AgentGuard 中的项目记录，不会删除本地 Git 仓库及源代码。', dialog)
    await button('取消', dialog).click()
    await row.waitFor()
    await button('删除', row).click()
    const removed = nextResponse('DELETE', projectPath)
    await button('确认删除', dialog).click()
    assert.equal((await removed).status(), 204)
    await text('尚未注册项目')
    assert.ok((await stat(join(repository, '.git'))).isDirectory())
    await nav('工作台')
    await statistic('项目总数', 0)
    console.log('PASS search, status filter, delete confirmation, preserved worktree and dashboard statistics')
  }
  assert.deepEqual(errors, [])
} finally {
  await browser.close()
}
