<script setup>
import { useRoute } from 'vue-router'
import { computed } from 'vue'
import { navigation } from '../../router/navigation.js'
import { useAppStore } from '../../stores/app.js'
import { useReportContext } from '../../stores/reportContext.js'

const app = useAppStore()
const route = useRoute()
const context = useReportContext()
const scoped = ['/changes', '/dependencies', '/knowledge', '/agents', '/risks', '/tasks', '/reports', '/testing']
const menuPath = computed(() => route.meta.menuPath || route.path)
const brandIcon = '/agentguard.svg'
</script>

<template>
  <nav class="sidebar" aria-label="主导航">
    <RouterLink class="brand" to="/dashboard" aria-label="AgentGuard 工作台">
      <img :src="brandIcon" width="36" height="36" alt="" />
      <span v-if="!app.sidebarCollapsed">{{ app.appName }}</span>
    </RouterLink>
    <el-menu
      class="sidebar-menu"
      :default-active="menuPath"
      :collapse="app.sidebarCollapsed"
      :collapse-transition="false"
      router
    >
      <el-menu-item v-for="item in navigation" :key="item.path" :index="item.path"
        :route="scoped.includes(item.path) ? context.destination(item.path) : item.path"
        :aria-label="item.description && !item.available ? item.title + '，待开发' : item.title"
        :aria-current="menuPath === item.path ? 'page' : undefined">
        <el-icon><component :is="item.icon" /></el-icon>
        <template #title>
          <span>{{ item.title }}</span>
          <span v-if="item.description && !item.available" class="menu-future">待开发</span>
        </template>
      </el-menu-item>
    </el-menu>
    <footer v-if="!app.sidebarCollapsed" class="sidebar-footer">
      <span>本地工作区</span><span class="mono">v{{ app.appVersion }}</span>
    </footer>
  </nav>
</template>
