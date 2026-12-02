import { createRouter, createWebHistory } from 'vue-router'
import { navigation } from './navigation.js'

export function createAppRouter(history = createWebHistory()) {
  const views = {
    '/dashboard': () => import('../views/dashboard/Dashboard.vue'),
    '/projects': () => import('../views/projects/ProjectList.vue'),
    '/changes': () => import('../views/changes/ChangeAnalysis.vue'),
    '/dependencies': () => import('../views/dependencies/DependencyAnalysis.vue'),
    '/knowledge': () => import('../views/knowledge/KnowledgeBase.vue'),
    '/llm': () => import('../views/llm/LLMPlayground.vue'),
    '/agents': () => import('../views/agents/AgentDashboard.vue'),
    '/risks': () => import('../views/risk/RiskDashboard.vue'),
    '/approvals': () => import('../views/approvals/ApprovalDashboard.vue'),
    '/remediations': () => import('../views/remediations/RemediationDashboard.vue'),
    '/tasks': () => import('../views/tasks/TaskCenter.vue'),
    '/reports': () => import('../views/reports/ReportCenter.vue'),
    '/testing': () => import('../views/reports/ReportCenter.vue'),
    '/system': () => import('../views/system/SystemStatus.vue'),
  }
  const router = createRouter({
    history,
    routes: [{
      path: '/',
      component: () => import('../layouts/MainLayout.vue'),
      children: [
        { path: '', redirect: '/dashboard' },
        ...navigation.map(({ path, title, description }) => ({
          path: path.slice(1),
          component: views[path] || (() => import('../views/common/ComingSoon.vue')),
          meta: { title, description },
        })),
        { path: 'projects/:id(\\d+)', name: 'project-detail',
          component: () => import('../views/projects/ProjectDetail.vue'),
          meta: { title: '项目详情', menuPath: '/projects' } },
        { path: 'projects/:id(\\d+)/commits', name: 'commit-history',
          component: () => import('../views/commits/CommitHistory.vue'),
          meta: { title: 'Git 提交历史', menuPath: '/projects' } },
        { path: 'projects/:id(\\d+)/dashboard', name: 'project-dashboard',
          component: () => import('../views/reports/ProjectOverview.vue'),
          meta: { title: '项目分析概览', menuPath: '/projects' } },
        { path: 'changes/history', name: 'change-history',
          component: () => import('../views/changes/ChangeHistory.vue'),
          meta: { title: 'Git 比较历史', menuPath: '/changes' } },
        { path: 'history', redirect: '/changes/history' },
        { path: 'changes/:comparisonId(\\d+)', name: 'change-detail',
          component: () => import('../views/changes/ChangeDetail.vue'),
          meta: { title: '代码差异', menuPath: '/changes' } },
        { path: 'structures/:analysisId(\\d+)', name: 'structure-analysis',
          component: () => import('../views/structures/StructureAnalysis.vue'),
          meta: { title: '代码结构分析', menuPath: '/changes' } },
        { path: 'dependencies/:dependencyId(\\d+)', name: 'dependency-analysis',
          component: () => import('../views/dependencies/DependencyAnalysis.vue'),
          meta: { title: '依赖影响分析', menuPath: '/dependencies' } },
        { path: 'knowledge/:knowledgeId(\\d+)', name: 'knowledge-detail',
          component: () => import('../views/knowledge/KnowledgeBase.vue'),
          meta: { title: '知识库详情', menuPath: '/knowledge' } },
        { path: ':pathMatch(.*)*', component: () => import('../views/common/NotFound.vue'),
          meta: { title: '页面未找到' } },
      ],
    }],
  })
  router.afterEach((to) => { document.title = `${to.meta.title || '工作台'} · AgentGuard` })
  return router
}
