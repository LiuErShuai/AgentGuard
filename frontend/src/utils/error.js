const httpMessages = {
  400: '请求有误，请检查输入。',
  404: '未找到所请求的资源。',
  422: '请求参数校验失败。',
  500: '后端发生内部错误。',
  502: '无法连接后端服务，请确认后端已启动。',
  503: '服务暂时不可用。',
}

export class RequestError extends Error {
  /**
   * @param {string} message
   * @param {{kind?: string, code?: string, status?: number}} options
   */
  constructor(message, { kind = 'unknown', code, status } = {}) {
    super(message)
    this.name = 'RequestError'
    this.kind = kind
    this.code = code
    this.status = status
  }
}

export function normalizeError(error) {
  if (error instanceof RequestError) return error
  if (error?.code === 'ERR_CANCELED') {
    return new RequestError('请求已取消。', { kind: 'cancelled', code: error.code })
  }
  if (['ECONNABORTED', 'ETIMEDOUT'].includes(error?.code)) {
    return new RequestError('请求超时，请检查服务后重试。', {
      kind: 'timeout', code: error.code,
    })
  }
  if (error?.response) {
    const { status, data } = error.response
    const code = typeof data?.code === 'string' ? data.code : undefined
    const message = code && typeof data.message === 'string' && data.message
      ? data.message : httpMessages[status] || '请求失败，请稍后重试。'
    return new RequestError(message, {
      kind: status === 502 ? 'offline' : 'http', code, status,
    })
  }
  if (error?.code === 'ERR_NETWORK') {
    return new RequestError(httpMessages[502], { kind: 'offline', code: error.code })
  }
  return new RequestError('应用遇到异常，请重试。')
}
