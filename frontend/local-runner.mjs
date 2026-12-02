import { existsSync } from 'node:fs'
import { createServer } from 'vite'

const marker = process.argv[2]
if (!marker) throw new Error('A local shutdown marker is required')
const server = await createServer()
await server.listen()
server.printUrls()
const watcher = setInterval(async () => {
  if (!existsSync(marker)) return
  clearInterval(watcher)
  await server.close()
}, 200)
