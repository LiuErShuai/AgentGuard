import { createApp } from 'vue'
import { createPinia } from 'pinia'
import {
  ElAlert, ElAside, ElBreadcrumb, ElBreadcrumbItem, ElButton, ElContainer,
  ElHeader, ElIcon, ElMain, ElMenu, ElMenuItem, ElTag,
} from 'element-plus'
import 'element-plus/dist/index.css'
import './assets/styles/global.css'
import App from './App.vue'
import { createAppRouter } from './router/index.js'
import { useAppStore } from './stores/app.js'
import { normalizeError } from './utils/error.js'

const app = createApp(App)
const pinia = createPinia()
app.use(pinia).use(createAppRouter())
for (const component of [
  ElAlert, ElAside, ElBreadcrumb, ElBreadcrumbItem, ElButton, ElContainer,
  ElHeader, ElIcon, ElMain, ElMenu, ElMenuItem, ElTag,
]) app.component(component.name, component)
app.config.errorHandler = (error) => {
  const problem = normalizeError(error)
  useAppStore(pinia).pageError = problem.message
}
app.mount('#app')
