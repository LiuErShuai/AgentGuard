import { defineStore } from 'pinia'

export const useAppStore = defineStore('app', {
  state: () => ({
    appName: 'AgentGuard',
    appVersion: '1.0.0',
    sidebarCollapsed: false,
    pageError: '',
  }),
  actions: {
    setSidebarCollapsed(value) {
      this.sidebarCollapsed = value
    },
    toggleSidebar() {
      this.setSidebarCollapsed(!this.sidebarCollapsed)
    },
  },
})
