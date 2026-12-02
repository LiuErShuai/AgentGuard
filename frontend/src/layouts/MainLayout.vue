<script setup>
import { onBeforeUnmount, onMounted, watch } from 'vue'
import AppHeader from '../components/layout/AppHeader.vue'
import AppSidebar from '../components/layout/AppSidebar.vue'
import { useAppStore } from '../stores/app.js'
import { useSystemStore } from '../stores/system.js'
import { useApprovalStore } from '../stores/approvals.js'
import { useTaskStore } from '../stores/tasks.js'

const app = useAppStore()
const system = useSystemStore()
const approval = useApprovalStore()
const tasks = useTaskStore()
watch(() => approval.session?.actor_id, (actor) => {
  tasks.stop()
  if (actor) tasks.follow()
}, { immediate:true })
onBeforeUnmount(tasks.stop)
if (window.matchMedia('(max-width: 760px)').matches) app.setSidebarCollapsed(true)
onMounted(() => {
  if (!system.lastCheckedAt && !system.checking) system.refreshSystemStatus()
  if (!approval.session) approval.restore()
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
