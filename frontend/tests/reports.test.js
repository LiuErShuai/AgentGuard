import { describe, expect, it } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { findPath, series } from '../src/components/reports/reportCharts.js'
import { useReportContext } from '../src/stores/reportContext.js'

describe('report visualization', () => {
  it('finds a directed dependency path and terminates on cycles', () => {
    const edges=[{source:'a',target:'b'},{source:'b',target:'a'},{source:'b',target:'c'}]
    expect(findPath(edges,'a','c')).toEqual(['a','b','c'])
    expect(findPath(edges,'c','a')).toEqual([])
    expect(findPath(edges,'a','a')).toEqual(['a'])
  })
  it('keeps missing risk scores unknown', () => {
    const chart=series(['one','two'],[null,31],'line')
    expect(chart.series[0].data).toEqual([null,31])
    expect(chart.xAxis.data).toEqual(['one','two'])
  })
})

it('carries only the selected project and comparison into supported entry points', () => {
  setActivePinia(createPinia())
  const context = useReportContext()
  context.selectComparison({ project_id:2, project_name:'QA', comparison_id:7,
    base_commit_sha:'base', target_commit_sha:'target' })
  expect(context.destination('/agents')).toEqual({path:'/agents',query:{project:'2',comparison:'7'}})
  expect(context.destination('/changes').query).toEqual({project:'2',base:'base',target:'target',mode:'custom'})
  context.select(3)
  expect(context.projectName).toBe('')
  expect(context.destination('/reports').query).toEqual({project:'3'})
  expect(context.destination('/changes').query).toEqual({project:'3'})
})
