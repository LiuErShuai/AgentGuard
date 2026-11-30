export const projectStatus = {
  active: { label: '正常', tone: 'success' },
  empty: { label: '空仓库', tone: 'info' },
  missing: { label: '路径丢失', tone: 'warning' },
  invalid: { label: '无效仓库', tone: 'danger' },
  unavailable: { label: '无法访问', tone: 'danger' },
}

export function branchLabel(project) {
  return project.current_branch || (project.head_commit ? '分离 HEAD' : '—')
}

const dateFormat = new Intl.DateTimeFormat('zh-CN', { dateStyle: 'medium', timeStyle: 'short' })

export function localDate(iso) {
  return iso ? dateFormat.format(new Date(iso)) : '—'
}
