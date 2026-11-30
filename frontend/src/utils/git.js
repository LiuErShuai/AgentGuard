export const changeTypes = {
  added: '新增', modified: '修改', deleted: '删除', renamed: '重命名',
  copied: '复制', type_changed: '类型变更', unknown: '未知',
}
export const comparisonStates = { completed: '已完成', partial: '部分结果', failed: '失败' }
export const shortSha = (sha) => sha?.slice(0, 12) || '空文件树'

export async function copyGitText(text) {
  await navigator.clipboard.writeText(text)
}
