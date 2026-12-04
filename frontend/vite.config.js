import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vite'
import { localConfig } from './local-config.js'

const { host, port, backendOrigin, apiPrefix } = localConfig()
const proxy = { '^/api(?:/|$)': { target: backendOrigin, changeOrigin: true } }
if (!/^\/api(?:\/|$)/.test(apiPrefix)) {
  proxy[`^${apiPrefix}(?:/|$)`] = { target: backendOrigin, changeOrigin: true }
}

export default defineConfig({
  plugins: [vue()],
  envDir: false,
  envPrefix: [],
  define: { 'import.meta.env.AGENTGUARD_API_PREFIX': JSON.stringify(apiPrefix) },
  server: {
    host, port, strictPort: true, proxy,
    fs: {
      deny: ['.env', '.env.*', '*.{crt,pem,key,p12,pfx,cer,der}', '.npmrc',
        '.yarnrc.yml', '**/.git/**', '**/agentguard.config.json'],
    },
  },
  test: { include: ['tests/**/*.test.js'] },
})
