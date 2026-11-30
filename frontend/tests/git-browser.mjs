import assert from 'node:assert/strict'
import { chromium } from 'playwright-core'
import { frontendOrigin, localConfig } from '../local-config.js'

const mode = process.argv[2]
const fixture = JSON.parse(process.env.AGENTGUARD_GIT_FIXTURE || '{}')
const config = localConfig()
const origin = frontendOrigin(config)
assert.ok(['create', 'after-restart'].includes(mode) && fixture.root && fixture.target && fixture.side,
  'Use create|after-restart with a disposable SQLite database and AGENTGUARD_GIT_FIXTURE.')
const executablePath = process.env.AGENTGUARD_BROWSER_PATH
const browser = await chromium.launch(executablePath ? { executablePath } : { channel: 'msedge' })
const page = await browser.newPage({ viewport: { width: 1440, height: 1100 } })
page.setDefaultTimeout(12_000)
const pageErrors = []
page.on('pageerror', (error) => pageErrors.push(error.message))
const name = 'Phase 04 Git 验收'
const api = `${origin}${config.apiPrefix}`
const text = (value, within = page) => within.getByText(value, { exact: true }).waitFor()
const button = (value, within = page) => within.getByRole('button', { name: value, exact: true })
const dropdown = (label) => page.getByLabel(label, { exact: true })

async function compare() {
  const next = page.waitForResponse((res) => res.request().method() === 'POST' &&
    /\/projects\/\d+\/comparisons$/.test(new URL(res.url()).pathname))
  await button('开始比较').click()
  const response = await next
  assert.equal(response.status(), 201, await response.text())
  await page.waitForURL(/\/changes\/\d+$/)
  return response.json()
}
async function chooseVersion(label, sha) {
  const region = page.getByRole('region', { name: label })
  await region.getByRole('combobox', { name: label, exact: true }).fill(sha)
  await button('读取提交', region).click()
  await region.locator('.git-version-result').waitFor()
}
async function chooseFile(path) {
  await dropdown('路径').fill(path)
  await button('筛选文件').click()
  await page.getByRole('region', { name: '文件差异' }).getByRole('heading', { name: path, exact: true }).waitFor()
}

try {
  if (mode === 'create') {
    await page.goto(`${origin}/projects`)
    await text('尚未注册项目')
    await button('新增项目').click()
    const dialog = page.getByRole('dialog')
    await dialog.getByRole('textbox', { name: '项目名称' }).fill(name)
    await dialog.getByRole('textbox', { name: '本地 Git 仓库路径' }).fill(fixture.root)
    await button('保存项目', dialog).click()
    await page.getByRole('link', { name, exact: true }).click()
    await page.waitForURL(/\/projects\/\d+$/)
    const id = page.url().split('/').at(-1)
    await page.getByRole('link', { name: 'Git 提交历史' }).click()
    await page.waitForURL(/\/projects\/\d+\/commits$/)
    await page.locator('option[value="refs/remotes/origin/main"]').waitFor({ state: 'attached' })
    await dropdown('分支').selectOption('refs/heads/merged')
    await text('合并提交')
    await dropdown('分支').selectOption('HEAD')
    await dropdown('提交信息').fill('资源')
    await button('搜索提交').click()
    await button('更新 Python 文件与资源').click()
    const detail = page.getByRole('region', { name: '提交详情' })
    await text(fixture.target, detail)
    await button('分析此次提交', detail).click()
    const parent = await compare()
    assert.equal(parent.base_commit_sha, fixture.base)
    assert.equal(parent.selected_parent_index, 0)
    if (fixture.expected) {
      for (const key of ['total_files', 'total_additions', 'total_deletions']) {
        assert.equal(parent.statistics[key], fixture.expected[key])
      }
    }
    await chooseFile('routine.py')
    await page.locator('.diff-addition code').first().waitFor()
    const deletion = page.locator('.diff-deletion').first()
    assert.equal(await deletion.getByLabel('旧行号').textContent(), '2')
    assert.equal(await deletion.getByLabel('新行号').textContent(), '')
    const addition = page.locator('.diff-addition').first()
    assert.equal(await addition.getByLabel('新行号').textContent(), '2')
    assert.match(await addition.locator('code').textContent(), /<img src=x onerror/)
    assert.equal(await page.locator('.diff-scroll img').count(), 0)
    if (process.env.AGENTGUARD_SCREENSHOT) await page.screenshot({ path: process.env.AGENTGUARD_SCREENSHOT })
    await chooseFile('asset.bin')
    await text('二进制文件没有文本差异。')
    await page.goto(`${origin}/changes?project=${id}`)
    await page.getByRole('radio', { name: '自定义版本比较' }).check()
    await chooseVersion('基准版本', fixture.side)
    await chooseVersion('目标版本', fixture.target)
    const custom = await compare()
    assert.equal(custom.base_commit_sha, fixture.side)
    assert.equal(custom.target_commit_sha, fixture.target)
    await page.goto(`${origin}/changes?project=${id}&mode=custom&base=${fixture.side}&target=${fixture.target}`)
    await button('交换版本').click()
    const reverse = await compare()
    assert.equal(reverse.base_commit_sha, fixture.target)
    assert.equal(reverse.target_commit_sha, fixture.side)
    await chooseFile('new.py')
    await text('删除', page.getByRole('region', { name: '文件差异' }))

    await page.goto(`${origin}/changes?project=${id}&target=${fixture.merge}`)
    await dropdown('父提交').selectOption('1')
    const merge = await compare()
    assert.equal(merge.selected_parent_index, 1)
    assert.equal(merge.base_commit_sha, fixture.side)
    await page.getByRole('link', { name: '返回比较历史' }).click()
    await page.locator('.git-history-table tbody tr').nth(3).waitFor()
    console.log('PASS browser Git branches, filter and detail, parent and custom comparisons, swap, merge parents, statistics and escaped Diff')
  } else {
    await page.goto(`${origin}/changes/history`)
    await page.locator('.git-history-table tbody tr').nth(3).waitFor()
    const response = await page.request.get(`${api}/comparisons`)
    const records = await response.json()
    assert.equal(records.total, 4)
    const parent = records.items.find((row) => row.compare_mode === 'parent' && row.target_commit_sha === fixture.target)
    await page.goto(`${origin}/changes/${parent.comparison_id}`)
    await chooseFile('routine.py')
    await page.locator('.diff-addition code').first().waitFor()
    await page.getByRole('link', { name: '返回比较历史' }).click()
    const row = page.locator('.git-history-table tbody tr').first()
    const deleting = await row.getByRole('link', { name: '查看' }).getAttribute('href')
    await button('删除', row).click()
    await button('确认删除', page.getByRole('dialog')).click()
    await page.getByRole('dialog').waitFor({ state: 'hidden' })
    assert.equal((await page.request.get(`${api}/comparisons/${deleting.split('/').at(-1)}`)).status(), 404)
    await page.goto(`${origin}/dashboard`)
    await page.getByRole('region', { name: '最近 Git 比较' }).getByText(/已保存 3 条比较/).waitFor()
    console.log('PASS persisted history and Patch after restart, deletion and dashboard update')
  }
  assert.deepEqual(pageErrors, [])
} finally {
  await browser.close()
}
