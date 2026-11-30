export const analysisStates = {
  completed: '已完成', partial: '部分完成', unsupported: '不支持', skipped: '已跳过', failed: '失败',
}
export const symbolTypes = {
  module: '模块', function: '函数', async_function: '异步函数', nested_function: '嵌套函数',
  class: '类', method: '方法', async_method: '异步方法', variable: '模块变量', class_attribute: '类属性',
}
export const symbolChanges = {
  added: '新增', deleted: '删除', modified: '修改', unchanged: '不变',
  moved: '位置变化', renamed: '重命名候选', unknown: '未知',
}

export function structureTree(changes) {
  const byKey = new Map()
  const roots = []
  const nodes = changes.map((change) => {
    const symbol = change.new_symbol || change.old_symbol
    const side = change.new_symbol ? 'target' : 'base'
    const node = { id: change.id, label: symbol.name, kind: symbol.symbol_type,
      status: change.change_type, side, children: [], parent: symbol.parent_symbol_key }
    if (change.old_symbol) byKey.set(`base:${change.old_symbol.symbol_key}`, node)
    if (change.new_symbol) byKey.set(`target:${change.new_symbol.symbol_key}`, node)
    return node
  })
  for (const node of nodes) {
    const parent = byKey.get(`${node.side}:${node.parent}`)
    if (parent) parent.children.push(node)
    else roots.push(node)
  }
  return roots
}
