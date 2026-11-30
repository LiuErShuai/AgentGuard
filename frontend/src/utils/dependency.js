export const nodeLabels = { module: '模块', class: '类', function: '函数', method: '方法' }
export const statusLabels = { resolved: '已解析', candidate: '候选', unresolved: '未解析', external: '外部' }
export const impactLabels = { direct: '直接影响', transitive: '传递影响', candidate: '候选影响',
  unresolved: '无法确定', change: '变更影响' }
export const relationLabels = { IMPORT: '导入', CALL: '调用', INHERIT: '继承' }

export function expression(edge) {
  const item = edge.evidence
  if (edge.edge_type !== 'IMPORT') return item.callee_expression || item.expression
  const module = '.'.repeat(item.relative_level) + (item.module || '')
  const alias = item.alias ? ` as ${item.alias}` : ''
  return item.import_type === 'from'
    ? `from ${module} import ${item.imported_name}${alias}` : `import ${module}${alias}`
}
