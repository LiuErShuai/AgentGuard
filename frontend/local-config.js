import { readFileSync } from 'node:fs'

const apiPath = /^(?:\/[A-Za-z0-9_-]+)+$/
const projectConfigPath = new URL('../agentguard.config.json', import.meta.url)

function origin(host, port) {
  const address = host.includes(':') ? `[${host}]` : host
  return `http://${address}:${port}`
}

export function localConfig(config = JSON.parse(readFileSync(projectConfigPath, 'utf8').replace(/^\uFEFF/, ''))) {
  const { host: backendHost, port: backendPort, api_prefix: apiPrefix,
    frontend_host: host, frontend_port: port } = config
  for (const [name, value] of Object.entries({ port: backendPort, frontend_port: port })) {
    if (!Number.isInteger(value) || value < 1 || value > 65535) {
      throw new Error(`${name} must be between 1 and 65535`)
    }
  }
  for (const [name, value] of Object.entries({ host: backendHost, frontend_host: host })) {
    if (typeof value !== 'string' || !/^[a-z\d.:-]+$/i.test(value)) {
      throw new Error(`${name} must be a hostname or IP address`)
    }
  }
  if (typeof apiPrefix !== 'string' || !apiPath.test(apiPrefix)) {
    throw new Error('api_prefix must be a path such as /api/v1')
  }
  return { host, port, backendOrigin: new URL(origin(backendHost, backendPort)).origin, apiPrefix }
}

export function frontendOrigin({ host, port }) {
  const localHost = { '0.0.0.0': '127.0.0.1', '::': '::1' }[host] || host
  return origin(localHost, port)
}
