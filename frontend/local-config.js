const apiPath = /^(?:\/[A-Za-z0-9_-]+)+$/

export function localConfig(env = process.env) {
  const host = env.AGENTGUARD_FRONTEND_HOST || '127.0.0.1'
  const port = Number(env.AGENTGUARD_FRONTEND_PORT || 5173)
  const backend = new URL(env.AGENTGUARD_BACKEND_URL || 'http://127.0.0.1:8000')
  const apiPrefix = env.VITE_API_PREFIX || '/api/v1'

  if (!Number.isInteger(port) || port < 1 || port > 65535) {
    throw new Error('AGENTGUARD_FRONTEND_PORT must be between 1 and 65535')
  }
  if (!['http:', 'https:'].includes(backend.protocol) || backend.username ||
    backend.password || backend.pathname !== '/' || backend.search || backend.hash) {
    throw new Error('AGENTGUARD_BACKEND_URL must be an HTTP(S) origin')
  }
  if (!apiPath.test(apiPrefix)) {
    throw new Error('VITE_API_PREFIX must be a path such as /api/v1')
  }
  return { host, port, backendOrigin: backend.origin, apiPrefix }
}

export function frontendOrigin({ host, port }) {
  const localHost = { '0.0.0.0': '127.0.0.1', '::': '::1' }[host] || host
  const address = localHost.includes(':') && !localHost.startsWith('[')
    ? `[${localHost}]` : localHost
  return `http://${address}:${port}`
}
