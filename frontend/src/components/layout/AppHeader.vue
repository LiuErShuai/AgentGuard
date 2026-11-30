<script setup>
import { Expand, Fold, Refresh } from '@element-plus/icons-vue'
import { useRoute } from 'vue-router'
import { useAppStore } from '../../stores/app.js'
import { useSystemStore } from '../../stores/system.js'
import StatusTag from '../common/StatusTag.vue'

const app = useAppStore()
const system = useSystemStore()
const route = useRoute()
</script>

<template>
  <div class="topbar">
    <el-button
      :icon="app.sidebarCollapsed ? Expand : Fold"
      :aria-label="app.sidebarCollapsed ? '展开侧边栏' : '折叠侧边栏'"
      aria-controls="sidebar-panel"
      :aria-expanded="!app.sidebarCollapsed"
      text
      @click="app.toggleSidebar()"
    />
    <el-breadcrumb separator="/" aria-label="当前位置">
      <el-breadcrumb-item v-if="route.path !== '/dashboard'" :to="{ path: '/dashboard' }">
        工作台
      </el-breadcrumb-item>
      <el-breadcrumb-item v-if="route.name === 'project-detail'" :to="{ path: '/projects' }">
        项目管理
      </el-breadcrumb-item>
      <el-breadcrumb-item>{{ route.meta.title }}</el-breadcrumb-item>
    </el-breadcrumb>
    <div class="topbar-tools">
      <span class="header-service-label">后端服务</span>
      <StatusTag :status="system.backendStatus" />
      <el-button :icon="Refresh" :loading="system.checking" aria-label="刷新系统状态"
        text @click="system.refreshSystemStatus()" />
    </div>
  </div>
</template>
