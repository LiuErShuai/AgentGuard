<script setup>
import { onMounted } from 'vue'
import AppHeader from '../components/layout/AppHeader.vue'
import AppSidebar from '../components/layout/AppSidebar.vue'
import { useAppStore } from '../stores/app.js'
import { useSystemStore } from '../stores/system.js'

const app = useAppStore()
const system = useSystemStore()
if (window.matchMedia('(max-width: 760px)').matches) app.setSidebarCollapsed(true)
onMounted(() => {
  if (!system.lastCheckedAt && !system.checking) system.refreshSystemStatus()
})
</script>

<template>
  <el-container class="app-shell" :class="{ 'sidebar-collapsed': app.sidebarCollapsed }">
    <el-aside id="sidebar-panel" class="app-aside" width="var(--nav-width)">
      <AppSidebar />
    </el-aside>
    <el-container direction="vertical" class="app-body">
      <el-header class="app-top" height="var(--top-height)"><AppHeader /></el-header>
      <el-main class="app-main">
        <div class="page-frame">
          <el-alert v-if="app.pageError" :title="app.pageError" type="error"
            show-icon @close="app.pageError = ''" />
          <RouterView />
        </div>
      </el-main>
    </el-container>
  </el-container>
</template>
