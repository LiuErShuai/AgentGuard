import { AxiosError } from 'axios'
import { describe, expect, it } from 'vitest'
import { localConfig } from '../local-config.js'
import { request } from '../src/api/request.js'

describe('API 请求', () => {
  it('使用站内路径、JSON Accept，并返回未包装的响应', async () => {
    const data = { status: 'healthy', service: 'AgentGuard Backend' }
    await expect(request.get('/health', {
      adapter: async (config) => {
        expect(config.baseURL).toBe(import.meta.env.AGENTGUARD_API_PREFIX)
        expect(config.headers.get('Accept')).toBe('application/json')
        expect(config.timeout).toBe(10_000)
        return { data }
      },
    })).resolves.toEqual(data)
  })

  it.each([
    [400, '请求有误'],
    [404, '未找到'],
    [422, '校验失败'],
    [500, '内部错误'],
    [503, '暂时不可用'],
  ])('将 HTTP %i 转换为中文错误', async (status, text) => {
    await expect(request.get('/health', {
      adapter: async () => { throw Object.assign(new Error(), { response: { status } }) },
    })).rejects.toMatchObject({ status, message: expect.stringContaining(text) })
  })

  it('保留后端的业务错误码及提示', async () => {
    await expect(request.get('/health/database', {
      adapter: async () => {
        throw Object.assign(new Error(), {
          response: { status: 503, data: { code: 'DATABASE_UNAVAILABLE', message: '数据库暂时不可用' } },
        })
      },
    })).rejects.toMatchObject({ status: 503, code: 'DATABASE_UNAVAILABLE', message: '数据库暂时不可用' })
  })

  it.each([['ERR_NETWORK', 'offline'], ['ECONNABORTED', 'timeout']])(
    '区分 %s 请求失败', async (code, kind) => {
      await expect(request.get('/health', {
        adapter: async () => { throw new AxiosError('internal detail', code) },
      })).rejects.toMatchObject({ kind })
    },
  )

  it('接受 AbortSignal 并保留取消语义', async () => {
    const controller = new AbortController()
    controller.abort()
    await expect(request.get('/health', { signal: controller.signal }))
      .rejects.toMatchObject({ kind: 'cancelled' })
  })

  it('拒绝外部 URL', async () => {
    await expect(request.get('https://example.invalid/health'))
      .rejects.toMatchObject({ code: 'INVALID_API_PATH' })
  })
})

describe('公开配置', () => {
  const baseConfig = {
    host: '127.0.0.1', port: 8000, api_prefix: '/api/v1',
    frontend_host: '127.0.0.1', frontend_port: 5173,
  }

  it('支持覆写端口、后端地址与 API 前缀', () => {
    expect(localConfig({
      ...baseConfig,
      frontend_port: 5188,
      port: 8009,
      api_prefix: '/local/v2',
    })).toMatchObject({ port: 5188, backendOrigin: 'http://127.0.0.1:8009', apiPrefix: '/local/v2' })
  })

  it.each([
    { frontend_port: 0 },
    { host: 'file:///tmp' },
    { api_prefix: '//example.invalid' },
  ])('拒绝非法配置 %o', (override) => {
    expect(() => localConfig({ ...baseConfig, ...override })).toThrow()
  })
})
