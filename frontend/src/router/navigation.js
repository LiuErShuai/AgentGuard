import {
  Box, Collection, Cpu, DataAnalysis, Document, Files, Grid,
  List, Operation, Timer, Warning,
} from '@element-plus/icons-vue'

export const navigation = [
  { path: '/dashboard', title: '工作台', icon: Grid },
  { path: '/projects', title: '项目管理', icon: Box, available: true, description: '登记本地项目，管理项目路径与基本信息。' },
  { path: '/changes', title: '代码变更分析', icon: Files, available: true, description: '比较 Git 提交，查看文件和行级差异。' },
  { path: '/dependencies', title: '依赖影响分析', icon: Operation, available: true, description: '沿模块依赖追踪变更影响范围。' },
  { path: '/knowledge', title: '项目知识库', icon: Collection, available: true, description: '索引历史提交并检索带出处的代码和文档。' },
  { path: '/llm', title: '模型试验台', icon: Cpu, available: true, description: '检查模型响应、提示模板与只读工具调用。' },
  { path: '/tasks', title: '分析任务', icon: List, description: '查看分析任务的进度与执行状态。' },
  { path: '/risks', title: '风险评估', icon: Warning, description: '结合静态证据与项目知识评估变更风险。' },
  { path: '/testing', title: '测试管理', icon: DataAnalysis, description: '查看测试建议与经授权的执行结果。' },
  { path: '/reports', title: '分析报告', icon: Document, description: '阅读代码变更、风险及测试分析结果。' },
  { path: '/history', title: '历史记录', icon: Timer, description: '回顾以往的分析活动。' },
]
