import {
  Box, Collection, Cpu, DataAnalysis, Document, Files, Grid,
  List, Operation, Warning,
} from '@element-plus/icons-vue'

export const navigation = [
  { path: '/dashboard', title: '工作台', icon: Grid },
  { path: '/projects', title: '项目管理', icon: Box, available: true, description: '登记本地项目，管理项目路径与基本信息。' },
  { path: '/changes', title: '代码变更分析', icon: Files, available: true, description: '比较 Git 提交，查看文件和行级差异。' },
  { path: '/dependencies', title: '依赖影响分析', icon: Operation, available: true, description: '沿模块依赖追踪变更影响范围。' },
  { path: '/knowledge', title: '项目知识库', icon: Collection, available: true, description: '索引历史提交并检索带出处的代码和文档。' },
  { path: '/llm', title: '模型试验台', icon: Cpu, available: true, description: '检查模型响应、提示模板与只读工具调用。' },
  { path: '/agents', title: 'Agent 工作流', icon: Operation, available: true, description: '查看并行分析、历史证据与复核结果。' },
  { path: '/tasks', title: '任务中心', icon: List, available: true, description: '查看分析任务、审批与修复的执行进度。' },
  { path: '/risks', title: '风险评估', icon: Warning, available: true, description: '查看风险评分、证据关系、历史比较及报告。' },
  { path: '/approvals', title: '人工审批', icon: List, available: true, description: '复核风险报告、提交审批决定并追踪审计。' },
  { path: '/remediations', title: '代码修复与验证', icon: Operation, available: true, description: '审批修复计划和补丁，在隔离工作区验证变更。' },
  { path: '/testing', title: '测试管理', icon: DataAnalysis, available: true, description: '查看独立测试计划和实际执行状态。' },
  { path: '/reports', title: '报告中心', icon: Document, available: true, description: '查看报告版本、证据和导出文件。' },
  { path: '/system', title: '系统状态', icon: Cpu, available: true, description: '查看本地服务与依赖状态。' },
]
