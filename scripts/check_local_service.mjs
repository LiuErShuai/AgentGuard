import { setTimeout } from 'node:timers/promises'
import { frontendOrigin, localConfig } from '../frontend/local-config.js'

async function identifyBackend(origin, prefix) {
  const root = await fetch(new URL('/', origin), { signal: AbortSignal.timeout(1200) })
  if (!root.ok) return false
  const identity = await root.json()
  if (identity?.status !== 'running' || typeof identity.application !== 'string' ||
    typeof identity.version !== 'string') return false
  const health = await fetch(new URL(`${prefix}/health`, origin), {
    signal: AbortSignal.timeout(1200),
  })
  if (!health.ok) return false
  const body = await health.json()
  return body?.status === 'healthy' && body.service === `${identity.application} Backend`
}

async function identifyFrontend(origin) {
  const response = await fetch(new URL('/', origin), { signal: AbortSignal.timeout(1200) })
  return response.ok && /<meta name="application-name" content="AgentGuard"\s*\/?>/i
    .test(await response.text())
}

async function probe(service, origin, prefix) {
  try {
    const identified = service === 'backend'
      ? await identifyBackend(origin, prefix)
      : await identifyFrontend(origin)
    return identified ? 'ready' : 'unknown'
  } catch (error) {
    return error.cause?.code === 'ECONNREFUSED' ? 'absent' : 'unknown'
  }
}

async function main() {
  const [, , service, command = 'probe'] = process.argv
  if (!['backend', 'frontend'].includes(service) || !['probe', 'wait'].includes(command)) {
    throw new Error('Usage: check_local_service.mjs backend|frontend [probe|wait]')
  }
  const config = localConfig()
  const origin = service === 'backend' ? config.backendOrigin : frontendOrigin(config)
  const deadline = Date.now() + (command === 'wait' ? 15_000 : 0)
  let state
  do {
    state = await probe(service, origin, config.apiPrefix)
    if (state === 'ready') {
      console.log(`AgentGuard ${service} is responding at ${origin}`)
      return
    }
    if (command === 'wait' && Date.now() < deadline) await setTimeout(400)
  } while (Date.now() < deadline)

  if (command === 'probe' && state === 'absent') {
    process.exitCode = 10
    return
  }
  console.error(`Could not verify AgentGuard ${service} at ${origin}. Check the port, configuration and service window.`)
  process.exitCode = 1
}

main().catch((error) => {
  console.error(error.message)
  process.exitCode = 1
})
