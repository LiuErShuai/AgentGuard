import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { resolve } from 'node:path'
import { chromium } from 'playwright-core'

const [directory, origin = 'http://127.0.0.1:8000'] = process.argv.slice(2)
if (!directory) throw new Error('Pass a local QA directory containing browser.json and flow.json')
const read = async (name) => JSON.parse((await readFile(resolve(directory, name), 'utf8')).replace(/^\uFEFF/, ''))
const auth = await read('browser.json')
const flow = await read('flow.json')
const browser = await chromium.launch({ channel:'msedge' })
try {
  const page = await browser.newPage({ viewport:{ width:1440, height:960 }, acceptDownloads:true })
  await page.addInitScript((owner) => localStorage.setItem('agentguard-workflow-owner',owner), auth.owner)
  await page.goto(origin+'/system')
  await page.getByRole('heading',{ name:'系统状态', exact:true }).waitFor()
  await page.getByText('未配置',{ exact:true }).waitFor()
  await page.getByText('仅静态验证',{ exact:true }).waitFor()
  await page.getByText('AgentGuard 1.0.0',{ exact:true }).waitFor()
  await page.getByRole('button',{ name:'刷新状态', exact:true }).click()
  await page.getByText('未配置',{ exact:true }).waitFor()
  await page.screenshot({ path:resolve(directory,'status.png'), fullPage:true })

  await page.goto(origin+'/reports?report='+flow.report)
  await page.getByLabel('审批凭据').fill(auth.token)
  await page.getByRole('button',{ name:'登录报告中心' }).click()
  const article = page.getByRole('article',{ name:'报告内容' })
  await article.getByText('暂无可计算的测试通过率').waitFor()
  await page.reload()
  await article.getByText('暂无可计算的测试通过率').waitFor()
  const download = page.waitForEvent('download')
  await article.getByRole('button',{ name:'导出 HTML', exact:true }).click()
  assert.match((await download).suggestedFilename(),/\.html$/)
  await article.getByRole('link',{ name:'项目概览', exact:true }).click()
  await page.getByRole('heading',{ name:'项目分析概览', exact:true }).waitFor()
  await page.getByText('无结果',{ exact:true }).waitFor()

  await page.goto(origin+'/reports?report=00000000-0000-0000-0000-000000000000')
  await page.getByText('报告来源不存在或不在授权范围内。').waitFor()
  let resume
  const pending = new Promise((resolve) => { resume = resolve })
  const listing = /\/reports\?/
  await page.route(listing, async (route) => { await pending; await route.continue() })
  await page.getByLabel('搜索报告').fill('不存在的报告标题')
  const loaded = page.waitForResponse((response) => listing.test(response.url()) && response.request().resourceType() !== 'document')
  await page.getByRole('button',{ name:'搜索', exact:true }).click()
  await page.getByText('正在读取报告…',{ exact:true }).waitFor()
  resume()
  assert.equal((await loaded).status(),200)
  await page.getByText('当前范围暂无统一报告').waitFor()
  console.log('Edge passed status, degraded model, report refresh, HTML download, dashboard, loading, empty and error')
} finally {
  await browser.close()
}
