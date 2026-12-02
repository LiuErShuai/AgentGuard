# Phase 15 系统集成检查

依据实际服务 OpenAPI、后端模块、前端路由和恢复副本清点。项目、Git 和静态分析沿用 Windows 回环单用户边界。任务、审批与统一报告具有后端项目角色和所有者约束。

## 数据库表

`agent_execution_logs`, `agent_findings`, `agent_workflow_runs`, `alembic_version`, `approval_assignments`, `approval_audit_logs`, `approval_decisions`, `approval_delegations`, `approval_policies`, `approval_requests`, `approval_revisions`, `approval_steps`, `change_comparisons`, `change_files`, `code_symbols`, `commits`, `comparison_test_plans`, `dependency_analyses`, `dependency_edges`, `dependency_nodes`, `evidence_relationships`, `impact_results`, `knowledge_bases`, `knowledge_documents`, `knowledge_index_jobs`, `llm_call_logs`, `projects`, `prompt_templates`, `remediation_events`, `remediation_sessions`, `remediation_versions`, `report_artifacts`, `report_catalog`, `risk_assessments`, `risk_findings`, `risk_history`, `risk_recommendations`, `risk_reports`, `risk_rule_executions`, `sqlite_sequence`, `structure_analyses`, `symbol_changes`, `task_attempts`, `task_dependencies`, `task_events`, `task_logs`, `tasks`, `tool_execution_logs`, `user_notifications`, `workflow_events`, `workflow_evidence`

## LangGraph 节点

`validate_request`, `load_analysis_context`, `supervisor_planner`, `dispatch_agents`, `specialist_worker`, `aggregate_results`, `evidence_validator`, `risk_assessment`, `review_agent`, `targeted_reanalysis`, `pause_for_review`, `finalize_report`, `handle_failure`

## 只读 Agent 工具

`get_candidate_test_files`, `get_project_info`, `get_commit_info`, `get_changed_files`, `get_git_diff`, `get_source_snippet`, `get_file_metadata`, `get_file_symbols`, `get_function_definition`, `get_class_definition`, `get_import_references`, `get_call_references`, `get_dependency_summary`, `get_direct_dependents`, `get_transitive_impact`, `find_dependency_path`, `get_circular_dependencies`, `search_project_knowledge`, `get_related_code_chunks`, `get_knowledge_document`

## 任务类型

`GIT_ANALYSIS`, `AST_ANALYSIS`, `DEPENDENCY_ANALYSIS`, `KNOWLEDGE_INDEX`, `KNOWLEDGE_REBUILD`, `LLM_ANALYSIS`, `AGENT_WORKFLOW`, `RISK_ASSESSMENT`, `APPROVAL_WORKFLOW`, `REMEDIATION_PLAN`, `PATCH_GENERATION`, `PATCH_VALIDATION`, `REMEDIATION_EXECUTION`, `TEST_PLAN_GENERATION`, `TEST_EXECUTION`, `RISK_REASSESSMENT`, `REPORT_GENERATION`

## API

### Application

- `GET /`

### Agent workflows

- `GET /api/v1/agent-workflows`
- `POST /api/v1/agent-workflows/change-safety/run`
- `POST /api/v1/agent-workflows/change-safety/run/stream`
- `GET /api/v1/agent-workflows/{run_id}`
- `GET /api/v1/agent-workflows/{run_id}/agents`
- `POST /api/v1/agent-workflows/{run_id}/cancel`
- `GET /api/v1/agent-workflows/{run_id}/checkpoints`
- `GET /api/v1/agent-workflows/{run_id}/events`
- `GET /api/v1/agent-workflows/{run_id}/evidence`
- `GET /api/v1/agent-workflows/{run_id}/findings`
- `POST /api/v1/agent-workflows/{run_id}/resume`
- `GET /api/v1/agent-workflows/{run_id}/status`
- `GET /api/v1/agent-workflows/{run_id}/stream`
- `GET /api/v1/agents`
- `GET /api/v1/agents/{name}`
- `GET /api/v1/agents/{name}/status`

### Approvals

- `GET /api/v1/approval-audit-logs`
- `GET /api/v1/approval-audit-logs/verify`
- `GET /api/v1/approval-audit-logs/{ident}`
- `GET /api/v1/approval-delegations`
- `POST /api/v1/approval-delegations`
- `POST /api/v1/approval-delegations/{ident}/revoke`
- `GET /api/v1/approval-policies`
- `POST /api/v1/approval-policies`
- `GET /api/v1/approval-policies/{ident}`
- `PUT /api/v1/approval-policies/{ident}`
- `POST /api/v1/approval-policies/{ident}/{state}`
- `GET /api/v1/approval-session`
- `GET /api/v1/approvals`
- `POST /api/v1/approvals`
- `GET /api/v1/approvals/my-pending`
- `GET /api/v1/approvals/{ident}`
- `POST /api/v1/approvals/{ident}/assignments`
- `POST /api/v1/approvals/{ident}/cancel`
- `POST /api/v1/approvals/{ident}/decisions`
- `POST /api/v1/approvals/{ident}/findings/{finding_id}/review`
- `GET /api/v1/approvals/{ident}/history`
- `POST /api/v1/approvals/{ident}/resume`
- `POST /api/v1/approvals/{ident}/revision-report`
- `POST /api/v1/approvals/{ident}/revisions`
- `GET /api/v1/approvals/{ident}/status`
- `GET /api/v1/approvals/{ident}/stream`
- `GET /api/v1/notifications`
- `POST /api/v1/notifications/read-all`
- `GET /api/v1/notifications/stream`
- `POST /api/v1/notifications/{ident}/read`
- `GET /api/v1/reviewers`

### Git history

- `GET /api/v1/comparisons`
- `DELETE /api/v1/comparisons/{comparison_id}`
- `GET /api/v1/comparisons/{comparison_id}`
- `GET /api/v1/comparisons/{comparison_id}/files`
- `GET /api/v1/comparisons/{comparison_id}/files/{file_id}`
- `GET /api/v1/projects/{project_id}/branches`
- `GET /api/v1/projects/{project_id}/commits`
- `GET /api/v1/projects/{project_id}/commits/{sha}`
- `GET /api/v1/projects/{project_id}/commits/{sha}/parents`
- `GET /api/v1/projects/{project_id}/comparisons`
- `POST /api/v1/projects/{project_id}/comparisons`

### Dependencies and static impact

- `GET /api/v1/comparisons/{comparison_id}/dependency-analyses`
- `GET /api/v1/dependency-analyses`
- `DELETE /api/v1/dependency-analyses/{analysis_id}`
- `GET /api/v1/dependency-analyses/{analysis_id}`
- `GET /api/v1/dependency-analyses/{analysis_id}/change-impact`
- `GET /api/v1/dependency-analyses/{analysis_id}/cycles`
- `GET /api/v1/dependency-analyses/{analysis_id}/edges`
- `GET /api/v1/dependency-analyses/{analysis_id}/graph`
- `POST /api/v1/dependency-analyses/{analysis_id}/impact/direct`
- `POST /api/v1/dependency-analyses/{analysis_id}/impact/transitive`
- `GET /api/v1/dependency-analyses/{analysis_id}/impacts`
- `GET /api/v1/dependency-analyses/{analysis_id}/impacts/{impact_id}`
- `GET /api/v1/dependency-analyses/{analysis_id}/nodes`
- `GET /api/v1/dependency-analyses/{analysis_id}/nodes/{node_key}`
- `GET /api/v1/dependency-analyses/{analysis_id}/nodes/{node_key}/dependencies`
- `GET /api/v1/dependency-analyses/{analysis_id}/nodes/{node_key}/dependents`
- `POST /api/v1/dependency-analyses/{analysis_id}/paths`
- `GET /api/v1/dependency-analyses/{analysis_id}/statistics`
- `GET /api/v1/dependency-impacts`
- `GET /api/v1/structure-analyses/{structure_id}/dependency-analyses`
- `POST /api/v1/structure-analyses/{structure_id}/dependency-analyses`

### Code structure

- `GET /api/v1/comparisons/{comparison_id}/structure-analyses`
- `POST /api/v1/comparisons/{comparison_id}/structure-analyses`
- `GET /api/v1/comparisons/{comparison_id}/structure-availability`
- `GET /api/v1/structure-analyses`
- `DELETE /api/v1/structure-analyses/{analysis_id}`
- `GET /api/v1/structure-analyses/{analysis_id}`
- `GET /api/v1/structure-analyses/{analysis_id}/calls`
- `GET /api/v1/structure-analyses/{analysis_id}/changes`
- `GET /api/v1/structure-analyses/{analysis_id}/changes/{change_id}`
- `GET /api/v1/structure-analyses/{analysis_id}/files`
- `GET /api/v1/structure-analyses/{analysis_id}/files/{file_id}`
- `GET /api/v1/structure-analyses/{analysis_id}/imports`
- `GET /api/v1/structure-analyses/{analysis_id}/symbols`
- `GET /api/v1/structure-analyses/{analysis_id}/symbols/{symbol_id}`

### Reports and dashboard

- `GET /api/v1/dashboard/activities`
- `GET /api/v1/dashboard/overview`
- `GET /api/v1/projects/{project_id}/dashboard`
- `GET /api/v1/reports`
- `POST /api/v1/reports/generate`
- `GET /api/v1/reports/sources`
- `GET /api/v1/reports/types`
- `GET /api/v1/reports/{report_id}`
- `GET /api/v1/reports/{report_id}/artifacts`
- `GET /api/v1/reports/{report_id}/content`
- `GET /api/v1/reports/{report_id}/download`
- `POST /api/v1/reports/{report_id}/export`
- `GET /api/v1/reports/{report_id}/versions`
- `GET /api/v1/statistics/{metric}`

### Health

- `GET /api/v1/health`
- `GET /api/v1/health/database`
- `GET /api/v1/health/dependencies`
- `GET /api/v1/health/ready`

### Project knowledge

- `GET /api/v1/knowledge-bases`
- `POST /api/v1/knowledge-bases`
- `DELETE /api/v1/knowledge-bases/{kb_id}`
- `GET /api/v1/knowledge-bases/{kb_id}`
- `PATCH /api/v1/knowledge-bases/{kb_id}`
- `GET /api/v1/knowledge-bases/{kb_id}/documents`
- `DELETE /api/v1/knowledge-bases/{kb_id}/documents/{doc_id}`
- `GET /api/v1/knowledge-bases/{kb_id}/documents/{doc_id}`
- `GET /api/v1/knowledge-bases/{kb_id}/documents/{doc_id}/chunks/{chunk_id}`
- `POST /api/v1/knowledge-bases/{kb_id}/index`
- `GET /api/v1/knowledge-bases/{kb_id}/index-jobs`
- `POST /api/v1/knowledge-bases/{kb_id}/rebuild`
- `POST /api/v1/knowledge-bases/{kb_id}/search`
- `GET /api/v1/knowledge-bases/{kb_id}/statistics`
- `GET /api/v1/knowledge-index-jobs/{job_id}`
- `POST /api/v1/knowledge-index-jobs/{job_id}/cancel`
- `POST /api/v1/knowledge-index-jobs/{job_id}/retry`
- `GET /api/v1/knowledge-index-jobs/{job_id}/statistics`

### Language model

- `GET /api/v1/llm/calls`
- `GET /api/v1/llm/calls/{call_id}`
- `POST /api/v1/llm/chat`
- `POST /api/v1/llm/chat/stream`
- `GET /api/v1/llm/health`
- `GET /api/v1/llm/models`
- `GET /api/v1/llm/prompts`
- `GET /api/v1/llm/prompts/{slug}`
- `POST /api/v1/llm/prompts/{slug}/preview`
- `GET /api/v1/llm/prompts/{slug}/versions`
- `POST /api/v1/llm/structured`
- `POST /api/v1/llm/tool-calling/run`
- `GET /api/v1/llm/tools`
- `GET /api/v1/llm/tools/{name}`
- `POST /api/v1/llm/tools/{name}/validate`
- `GET /api/v1/llm/usage`

### Projects

- `GET /api/v1/projects`
- `POST /api/v1/projects`
- `GET /api/v1/projects/statistics`
- `POST /api/v1/projects/validate`
- `DELETE /api/v1/projects/{project_id}`
- `GET /api/v1/projects/{project_id}`
- `PATCH /api/v1/projects/{project_id}`
- `POST /api/v1/projects/{project_id}/refresh`

### Remediation

- `GET /api/v1/remediations`
- `POST /api/v1/remediations`
- `GET /api/v1/remediations/{ident}`
- `POST /api/v1/remediations/{ident}/apply`
- `POST /api/v1/remediations/{ident}/approvals`
- `GET /api/v1/remediations/{ident}/approvals/{approval_id}`
- `DELETE /api/v1/remediations/{ident}/approvals/{stage}`
- `GET /api/v1/remediations/{ident}/assets/{asset}`
- `POST /api/v1/remediations/{ident}/cancel`
- `GET /api/v1/remediations/{ident}/events`
- `POST /api/v1/remediations/{ident}/executions`
- `POST /api/v1/remediations/{ident}/executions/analyze`
- `POST /api/v1/remediations/{ident}/finish`
- `POST /api/v1/remediations/{ident}/patches`
- `POST /api/v1/remediations/{ident}/patches/generate`
- `POST /api/v1/remediations/{ident}/patches/review`
- `POST /api/v1/remediations/{ident}/patches/review/generate`
- `POST /api/v1/remediations/{ident}/plans`
- `POST /api/v1/remediations/{ident}/plans/generate`
- `POST /api/v1/remediations/{ident}/reassess`
- `POST /api/v1/remediations/{ident}/reports`
- `GET /api/v1/remediations/{ident}/reports/{report_id}/download`
- `POST /api/v1/remediations/{ident}/retry`
- `GET /api/v1/remediations/{ident}/status`
- `GET /api/v1/remediations/{ident}/stream`
- `POST /api/v1/remediations/{ident}/test-plans`
- `GET /api/v1/remediations/{ident}/versions/{kind}`

### Risk assessments

- `GET /api/v1/risk-assessments`
- `POST /api/v1/risk-assessments`
- `GET /api/v1/risk-assessments/{assessment_id}`
- `GET /api/v1/risk-assessments/{assessment_id}/evidence`
- `GET /api/v1/risk-assessments/{assessment_id}/findings`
- `GET /api/v1/risk-assessments/{assessment_id}/findings/{finding_id}`
- `GET /api/v1/risk-assessments/{assessment_id}/history`
- `GET /api/v1/risk-assessments/{assessment_id}/recommendations`
- `POST /api/v1/risk-assessments/{assessment_id}/reports`
- `GET /api/v1/risk-assessments/{assessment_id}/rules`
- `GET /api/v1/risk-assessments/{assessment_id}/score`
- `GET /api/v1/risk-assessments/{assessment_id}/statistics`
- `GET /api/v1/risk-reports`
- `GET /api/v1/risk-reports/{report_id}`
- `GET /api/v1/risk-reports/{report_id}/download`
- `GET /api/v1/risk-reports/{report_id}/preview`
- `GET /api/v1/risk-rules`
- `GET /api/v1/risk-rules/{rule_id}`

### Tasks

- `GET /api/v1/tasks`
- `POST /api/v1/tasks`
- `GET /api/v1/tasks/resources`
- `GET /api/v1/tasks/statistics`
- `GET /api/v1/tasks/stream`
- `GET /api/v1/tasks/types`
- `GET /api/v1/tasks/{ident}`
- `GET /api/v1/tasks/{ident}/attempts`
- `POST /api/v1/tasks/{ident}/cancel`
- `GET /api/v1/tasks/{ident}/children`
- `GET /api/v1/tasks/{ident}/dependencies`
- `GET /api/v1/tasks/{ident}/events`
- `GET /api/v1/tasks/{ident}/logs`
- `POST /api/v1/tasks/{ident}/pause`
- `GET /api/v1/tasks/{ident}/progress`
- `GET /api/v1/tasks/{ident}/result`
- `POST /api/v1/tasks/{ident}/resume`
- `POST /api/v1/tasks/{ident}/retry`
- `GET /api/v1/tasks/{ident}/status`
- `GET /api/v1/tasks/{ident}/stream`
- `GET /api/v1/tasks/{ident}/test-plan`
