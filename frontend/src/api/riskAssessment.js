import { request } from './request.js'
import { workflowOwner } from './agentWorkflow.js'

const root = '/risk-assessments'
const reports = '/risk-reports'
const headers = () => ({ 'X-AgentGuard-Workflow-Owner': workflowOwner() })
const item = (id) => root + '/' + encodeURIComponent(id)
const report = (id) => reports + '/' + encodeURIComponent(id)

export const getAssessments = (params) => request.get(root, { params, headers: headers() })
export const getAssessment = (id) => request.get(item(id), { headers: headers() })
export const startAssessment = (payload) => request.post(root, payload, { headers: headers(), timeout: 130_000 })
export const getRiskHistory = (id, previousId) => request.get(item(id) + '/history', {
  headers: headers(), params: { previous_id: previousId || undefined },
})
export const getRiskGraph = (id) => request.get(item(id) + '/evidence', { headers: headers() })
export const getRuleCatalog = () => request.get('/risk-rules')
export const listReports = (id, page = 1) => request.get(reports, { headers: headers(), params: { assessment_id: id, page } })
export const makeReport = (id) => request.post(item(id) + '/reports', null, { headers: headers(), timeout: 130_000 })
export const previewReport = (id, format) => request.get(report(id) + '/preview', {
  headers: headers(), params: { format }, responseType: 'text', transformResponse: [(body) => body],
})
export const downloadReport = (id, format) => request.get(report(id) + '/download', {
  headers: headers(), params: { format }, responseType: 'blob',
})
