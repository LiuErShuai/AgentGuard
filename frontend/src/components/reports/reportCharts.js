export const colors = { risk:'#a7513d', base:'#4887a3', highlight:'#bc7027', grey:'#536878' }

export function series(labels, values, type = 'bar', color = colors.base) {
  return {
    grid:{left:50,right:18,top:25,bottom:40},
    xAxis:{type:'category',data:labels,axisLabel:{color:colors.grey,hideOverlap:true}},
    yAxis:{type:'value',axisLabel:{color:colors.grey}},
    series:[{type,data:values,itemStyle:{color},lineStyle:{color},barMaxWidth:42}],
  }
}

export function findPath(edges, origin, target) {
  if (!origin || !target) return []
  const children = new Map()
  for (const edge of edges) {
    const list = children.get(edge.source) || []
    list.push(edge.target)
    children.set(edge.source, list)
  }
  const queue = [origin]
  const previous = new Map([[origin, null]])
  for (const node of queue) {
    if (node === target) {
      const result = []
      for (let step = node; step != null; step = previous.get(step)) result.unshift(step)
      return result
    }
    for (const next of children.get(node) || []) {
      if (previous.has(next)) continue
      previous.set(next,node)
      queue.push(next)
    }
  }
  return []
}
