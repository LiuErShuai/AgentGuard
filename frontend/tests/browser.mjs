import assert from 'node:assert/strict'
import { setTimeout } from 'node:timers/promises'
import { chromium } from 'playwright-core'
import { frontendOrigin, localConfig } from '../local-config.js'

const config = localConfig()
const origin = frontendOrigin(config)
const backendHealth = `${config.apiPrefix}/health`
const databaseHealth = `${backendHealth}/database`
const offline = process.argv.includes('--offline')
const recover = process.argv.includes('--recover')
const executablePath = process.env.AGENTGUARD_BROWSER_PATH || undefined
const browser = await chromium.launch(executablePath ? { executablePath } : { channel: 'msedge' })
const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } })
const errors = []
page.on('pageerror', (error) => errors.push(error.message))
const refresh = () => page.getByRole('button', { name: '重新检测' }).click()
const status = (probe, label, timeout = 6000) => page.locator(`[data-probe="${probe}"]`)
  .getByText(label, { exact: true }).waitFor({ timeout })
const responseFor = (path) => page.waitForResponse((res) => new URL(res.url()).pathname === path)

try {
  const backendResponse = responseFor(backendHealth)
  const dbResponse = responseFor(databaseHealth)
  await page.goto(origin)
  await page.waitForURL(`${origin}/dashboard`)
  const statuses = (await Promise.all([backendResponse, dbResponse])).map((res) => res.status())
  if (offline) {
    assert.deepEqual(statuses, [502, 502])
    await Promise.all([status('backend', '离线'), status('database', '离线')])
    console.log('PASS absent backend: real Vite 502 and both offline states')
    if (recover) {
      const deadline = Date.now() + 50_000
      let ready = false
      while (!ready && Date.now() < deadline) {
        ready = await fetch(new URL(backendHealth, config.backendOrigin), {
          signal: AbortSignal.timeout(1000),
        }).then((res) => res.ok, () => false)
        if (!ready) await setTimeout(400)
      }
      assert.ok(ready, 'Backend did not restart within the recovery test window')
      await refresh()
      await Promise.all([status('backend', '正常'), status('database', '正常')])
      console.log('PASS manual refresh after actual backend restart')
    }
  } else {
    assert.deepEqual(statuses, [200, 200])
    await Promise.all([status('backend', '正常'), status('database', '正常')])
    await page.locator('.topbar').getByText('正常', { exact: true }).waitFor()
    await page.locator('.connection[aria-busy="false"]').waitFor()
    console.log('PASS real FastAPI and SQLite through Vite proxy')

    if (process.env.AGENTGUARD_SCREENSHOT) {
      await page.screenshot({ path: process.env.AGENTGUARD_SCREENSHOT })
    }

    await page.route(`${origin}${databaseHealth}`, (route) => route.fulfill({
      status: 503, json: { code: 'DATABASE_UNAVAILABLE', message: '数据库暂时不可用' },
    }))
    await refresh()
    await Promise.all([status('backend', '正常'), status('database', '不可用')])
    await page.getByText('数据库暂时不可用', { exact: true }).waitFor()
    await page.unroute(`${origin}${databaseHealth}`)
    console.log('PASS independent database failure via controlled HTTP 503')

    let release
    const hold = new Promise((resolve) => { release = resolve })
    await page.route(`${origin}${backendHealth}`, async (route) => {
      await hold
      await route.abort().catch(() => {})
    })
    try {
      await refresh()
      await status('backend', '检测中')
      await page.getByText('请求超时，请检查服务后重试。', { exact: true }).waitFor({ timeout: 13_000 })
      await status('backend', '不可用')
      await status('database', '正常')
    } finally {
      release()
      await page.unroute(`${origin}${backendHealth}`)
    }
    console.log('PASS loading and true Axios request timeout')

    await refresh()
    await Promise.all([status('backend', '正常'), status('database', '正常')])
    console.log('PASS manual recovery to real backend responses')

    await page.getByRole('button', { name: '折叠侧边栏' }).click()
    await page.locator('.app-shell.sidebar-collapsed').waitFor()
    await page.getByRole('button', { name: '展开侧边栏' }).click()
    await page.locator('.sidebar').getByText('依赖影响分析', { exact: true }).click()
    await page.waitForURL(`${origin}/dependencies`)
    await page.getByRole('heading', { name: '依赖影响分析', exact: true }).waitFor()
    await page.getByRole('heading', { name: '依赖分析记录', exact: true }).waitFor()
    assert.equal(await page.title(), '依赖影响分析 · AgentGuard')
    assert.equal(await page.locator('li[aria-current="page"]').count(), 1)
    await page.reload()
    await page.getByRole('heading', { name: '依赖影响分析', exact: true }).waitFor()
    await page.getByRole('link', { name: '返回工作台' }).click()
    await page.waitForURL(`${origin}/dashboard`)
    await page.goto(`${origin}/unknown/page`)
    await page.getByRole('heading', { name: '页面未找到', exact: true }).waitFor()
    console.log('PASS sidebar, named route, direct refresh and 404')

    await page.setViewportSize({ width: 530, height: 740 })
    await page.goto(`${origin}/dashboard`)
    await page.getByRole('heading', { name: 'AgentGuard', exact: true }).waitFor()
    await page.locator('.app-shell.sidebar-collapsed').waitFor()
    const overflow = await page.locator('.app-main').evaluate((el) => el.scrollWidth - el.clientWidth)
    assert.ok(overflow <= 1, `Narrow viewport overflow: ${overflow}px`)
    console.log('PASS narrow viewport without horizontal content overflow')
  }
  assert.deepEqual(errors, [])
} finally {
  await browser.close()
}
