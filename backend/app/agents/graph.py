import asyncio
import operator
from hashlib import sha256
from time import monotonic
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send, interrupt
from pydantic import ValidationError

from app.agents.registry import SPECIALISTS
from app.agents.schemas import (
    AgentGuardAnalysisReport,
    Evidence,
    ResumeRequest,
    RiskFinding,
)
from app.core.exceptions import AppError
from app.knowledge.loaders import safe_path
from app.llm.tools import json_text
from app.schemas.llm import Scope


class AgentGuardState(TypedDict, total=False):
    run_id: str
    scope: dict
    request: dict
    plan: dict
    tasks: list[str]
    worker: str
    attempt: int
    findings: Annotated[list[dict], operator.add]
    evidence: Annotated[list[dict], operator.add]
    errors: Annotated[list[str], operator.add]
    warnings: Annotated[list[str], operator.add]
    latest: dict
    validated_evidence: dict
    risks: list[dict]
    risk_ok: bool
    review: dict | None
    review_passed: bool
    human_partial: bool
    decision: str
    report: dict


class EvidenceValidator:
    def __init__(self, state, limit):
        scope = Scope.model_validate(state["scope"])
        self.catalog = {}
        for item in state.get("evidence", []):
            try:
                row = Evidence.model_validate(item)
            except ValidationError:
                continue
            if (
                row.project_id == scope.project_id
                and row.commit_sha == scope.commit_sha
                and (not row.file_path or safe_path(row.file_path))
            ):
                self.catalog.setdefault(row.evidence_id, item)
            if len(self.catalog) >= limit:
                break

    def invalid(self, references):
        return set(references).difference(self.catalog)


class RiskPolicyEngine:
    def validate(self, proposed, evidence, limit):
        findings, dropped, identities = [], [], set()
        for item in proposed:
            row = RiskFinding.model_validate(item)
            citations = [evidence[ref] for ref in row.evidence_refs if ref in evidence]
            paths = {ref["file_path"] for ref in citations}
            symbols = {ref["symbol_name"] for ref in citations}
            if (
                len(citations) != len(row.evidence_refs)
                or not set(row.affected_files).issubset(paths)
                or not set(row.affected_symbols).issubset(symbols)
            ):
                dropped.append("已剔除缺少有效出处或资产不匹配的候选风险。")
                continue
            identity = [
                row.category,
                row.title.casefold(),
                sorted(set(row.evidence_refs)),
            ]
            canonical = (
                "finding_" + sha256(json_text(identity).encode()).hexdigest()[:20]
            )
            if canonical in identities:
                continue
            if len(findings) >= limit:
                dropped.append("候选风险超过保留数量上限。")
                break
            identities.add(canonical)
            update = {
                "finding_id": canonical,
                "evidence_refs": list(dict.fromkeys(row.evidence_refs)),
            }
            if (
                row.severity in {"HIGH", "CRITICAL"}
                and len({ref["source_type"] for ref in citations}) < 2
            ):
                update["severity"] = "UNKNOWN"
                update["limitations"] = [
                    *row.limitations[:7],
                    "缺少独立来源校验，等级待确认。",
                ]
            findings.append(row.model_copy(update=update).model_dump(mode="json"))
        return findings, list(dict.fromkeys(dropped))


class WorkflowNodes:
    def __init__(self, service):
        self.service = service
        self.settings = service.settings
        self.slots = asyncio.Semaphore(
            self.settings.agentguard_langgraph_max_parallel_agents
        )

    async def run_agent(self, state, name, inputs):
        run_id, round_num = state["run_id"], state.get("attempt", 0)
        attempt = round_num * (self.settings.agentguard_langgraph_max_retries + 1)
        scope = Scope.model_validate(state["scope"])
        agent = self.service.registry.get(name)
        for retry in range(self.settings.agentguard_langgraph_max_retries + 1):
            index = attempt + retry
            prior = self.service.agent_record(run_id, name, index)
            if prior and prior.get("status") in {"COMPLETED", "PARTIAL", "BLOCKED"}:
                return prior
            self.service.record_agent(run_id, agent, index, {"status": "RUNNING"})
            start = monotonic()
            try:
                async with (
                    self.slots,
                    asyncio.timeout(self.settings.agentguard_langgraph_agent_timeout),
                ):
                    answer = await self.service.manager.execute(
                        name, scope, state["request"], inputs
                    )
                    if "result" in answer:
                        answer["result"] = agent.schema.model_validate(
                            answer["result"]
                        ).model_dump(mode="json")
            except (TimeoutError, AppError) as error:
                code = getattr(error, "code", "WORKFLOW_AGENT_TIMEOUT")
                status = (
                    "BLOCKED"
                    if code
                    in {
                        "LLM_KEY_MISSING",
                        "LLM_MODEL_MISSING",
                        "LLM_CAPABILITY_UNAVAILABLE",
                        "LLM_INVALID_ENDPOINT",
                    }
                    else "FAILED"
                )
                answer = {"status": status, "error_code": code}
            except ValidationError:
                answer = {
                    "status": "FAILED",
                    "error_code": "LLM_INVALID_STRUCTURED_OUTPUT",
                }
            except Exception:
                answer = {"status": "FAILED", "error_code": "WORKFLOW_AGENT_FAILED"}
            answer["duration_ms"] = int((monotonic() - start) * 1000)
            self.service.record_agent(run_id, agent, index, answer)
            if answer["status"] != "FAILED" or answer.get("error_code") not in {
                "LLM_TIMEOUT",
                "LLM_RATE_LIMIT",
                "LLM_UPSTREAM_FAILURE",
                "LLM_CONNECTION_FAILED",
                "WORKFLOW_AGENT_TIMEOUT",
                "LLM_INVALID_STRUCTURED_OUTPUT",
            }:
                break
            if retry < self.settings.agentguard_langgraph_max_retries:
                await asyncio.sleep(min(2, 0.25 * 2**retry))
        return answer

    async def validate_request(self, state):
        self.service.validate(state["request"])
        return {"attempt": 0}

    async def load_analysis_context(self, state):
        fixed = self.service.validate(state["request"])
        return {"scope": fixed.model_dump(mode="json")}

    async def supervisor_planner(self, state):
        requested = state["request"]["agents"]
        allowed = [
            name
            for name in (requested or SPECIALISTS)
            if self.service.registry.enabled(name)
        ]
        if not allowed:
            return {"errors": ["WORKFLOW_NO_ENABLED_SPECIALISTS"], "tasks": []}
        result = await self.run_agent(state, "supervisor", {"allowed_agents": allowed})
        if result["status"] != "COMPLETED":
            return {
                "errors": [result.get("error_code", "WORKFLOW_SUPERVISOR_FAILED")],
                "tasks": [],
            }
        plan = result["result"]
        if not set(plan["required_agents"]).issubset(allowed):
            return {"errors": ["WORKFLOW_AGENT_NOT_ALLOWED"], "tasks": []}
        tasks = list(dict.fromkeys(requested or plan["required_agents"]))
        return {"plan": {**plan, "required_agents": tasks}, "tasks": tasks}

    async def dispatch_agents(self, state):
        return {}

    @staticmethod
    def dispatch(state):
        return [
            Send(
                "specialist_worker",
                {
                    "run_id": state["run_id"],
                    "scope": state["scope"],
                    "request": state["request"],
                    "worker": name,
                    "attempt": state["attempt"],
                },
            )
            for name in state["tasks"]
        ] or "aggregate_results"

    async def specialist_worker(self, state):
        name = state["worker"]
        result = await self.run_agent(state, name, {"round": state["attempt"]})
        return {
            "findings": [{"agent": name, "attempt": state["attempt"], **result}],
            "evidence": result.get("evidence", []),
            "warnings": result.get("warnings", []),
        }

    async def aggregate_results(self, state):
        latest = {}
        for record in sorted(state.get("findings", []), key=lambda row: row["attempt"]):
            latest[record["agent"]] = record
        return {"latest": latest}

    async def evidence_validator(self, state):
        validator = EvidenceValidator(
            state, self.settings.agentguard_langgraph_max_evidence
        )
        latest, warnings = {}, []
        for name, row in state["latest"].items():
            result = row.get("result")
            if result is None:
                latest[name] = row
                continue
            invalid = validator.invalid(result["evidence_refs"])
            own = {item["evidence_id"] for item in row.get("evidence", [])}
            if (
                invalid
                or set(result["evidence_refs"]).difference(own)
                or (own and not result["evidence_refs"])
            ):
                warnings.append(f"{name} 的结果缺少有效证据引用。")
                latest[name] = {**row, "status": "PARTIAL", "result": None}
            else:
                latest[name] = row
        self.service.emit(
            state["run_id"],
            "evidence_collected",
            node="evidence_validator",
            message=f"已核对 {len(validator.catalog)} 项证据",
        )
        return {
            "validated_evidence": validator.catalog,
            "latest": latest,
            "warnings": warnings,
        }

    async def risk_assessment(self, state):
        evidence = state["validated_evidence"]
        if not evidence:
            return {
                "risks": [],
                "risk_ok": False,
                "warnings": ["缺少可复核证据，风险评估受限。"],
            }
        summaries = {
            name: excerpt(row["result"], 650)
            for name, row in state["latest"].items()
            if row.get("result")
        }
        catalog = {
            key: {
                "file_path": row["file_path"],
                "symbol_name": row["symbol_name"],
                "source_type": row["source_type"],
            }
            for key, row in list(evidence.items())[:28]
        }
        response = await self.run_agent(
            state,
            "risk_assessment",
            {
                "evidence": catalog,
                "untrusted_analyses": summaries,
            },
        )
        if response["status"] != "COMPLETED":
            return {"risks": [], "risk_ok": False, "warnings": ["风险评估未完成。"]}
        risk = response["result"]
        validated, rejected = RiskPolicyEngine().validate(
            risk["findings"], evidence, self.settings.agentguard_langgraph_max_findings
        )
        return {
            "risks": validated,
            "risk_ok": True,
            "warnings": [*risk["limitations"], *rejected],
        }

    async def review_agent(self, state):
        if not state["validated_evidence"]:
            return {"review": None, "review_passed": False}
        response = await self.run_agent(
            state,
            "review",
            {
                "untrusted_findings": excerpt(state["risks"], 3600),
                "finding_ids": [row["finding_id"] for row in state["risks"]],
                "evidence_ids": list(state["validated_evidence"])[:45],
                "specialist_statuses": {
                    name: row["status"] for name, row in state["latest"].items()
                },
            },
        )
        review = response.get("result")
        finding_ids = {row["finding_id"] for row in state["risks"]}
        if not review:
            return {
                "review": None,
                "review_passed": False,
                "warnings": ["审查未完成。"],
            }
        verified, rejected = (
            set(review["verified_findings"]),
            set(review["rejected_findings"]),
        )
        valid = (
            state.get("risk_ok")
            and review["passed"]
            and verified == finding_ids
            and not rejected
            and not review["missing_evidence"]
            and not review["inconsistencies"]
        )
        risks = [
            row for row in state["risks"] if row["finding_id"] in verified - rejected
        ]
        if (verified | rejected).difference(finding_ids):
            valid = False
        return {"review": review, "review_passed": bool(valid), "risks": risks}

    def after_review(self, state):
        incomplete = any(
            row["status"] != "COMPLETED" for row in state["latest"].values()
        )
        if (not state["review_passed"] or incomplete) and self.can_retry(state):
            return "targeted_reanalysis"
        if (
            state["request"]["pause_for_review"]
            or self.settings.agentguard_langgraph_enable_review_interrupt
        ):
            return "pause_for_review"
        return "finalize_report"

    def can_retry(self, state):
        return state["attempt"] < self.settings.agentguard_langgraph_max_reanalysis

    async def targeted_reanalysis(self, state):
        tasks = [
            name
            for name, row in state["latest"].items()
            if row["status"] in {"FAILED", "PARTIAL"}
        ]
        return {"attempt": state["attempt"] + 1, "tasks": tasks}

    async def pause_for_review(self, state):
        answer = interrupt(
            {
                "workflow_run_id": state["run_id"],
                "review_passed": state["review_passed"],
                "finding_count": len(state["risks"]),
            }
        )
        decision = ResumeRequest.model_validate(answer).decision
        return {"human_partial": decision == "finish_partial", "decision": decision}

    def after_pause(self, state):
        if state.get("decision") == "retry" and self.can_retry(state):
            return "targeted_reanalysis"
        return "finalize_report"

    async def finalize_report(self, state):
        return {"report": make_report(state)}

    async def handle_failure(self, state):
        return {"report": make_report(state, status="FAILED")}


def excerpt(value, limit):
    text = json_text(value)
    return text if len(text) <= limit else text[:limit] + "（已截断）"


def make_report(state, status=None):
    scope = state["scope"]
    latest = state.get("latest", {})
    if status is None:
        complete = (
            state.get("review_passed")
            and latest
            and all(row["status"] == "COMPLETED" for row in latest.values())
            and not state.get("human_partial")
        )
        status = "COMPLETED" if complete else "PARTIAL"
    risks = state.get("risks", [])
    limitations = [*state.get("errors", []), *state.get("warnings", [])]
    if not state.get("review_passed"):
        limitations.append("审查尚未通过，风险等级仅供核验。")
    limitations.extend(
        f"{name} · {row['status']}"
        for name, row in latest.items()
        if row["status"] != "COMPLETED"
    )
    return AgentGuardAnalysisReport(
        workflow_run_id=state["run_id"],
        project_id=scope["project_id"],
        comparison_id=scope["comparison_id"],
        commit_sha=scope["commit_sha"],
        overall_status=status,
        analysis_plan=state.get("plan"),
        specialist_results={
            name: row["result"] for name, row in latest.items() if row.get("result")
        },
        evidence_registry=list(state.get("validated_evidence", {}).values()),
        risk_findings=risks,
        review_result=state.get("review"),
        limitations=list(dict.fromkeys(limitations))[:40],
        recommendations=list(
            dict.fromkeys(note for row in risks for note in row["recommendations"])
        )[:20],
    ).model_dump(mode="json")


def build_change_safety_graph(service, checkpointer):
    nodes = WorkflowNodes(service)
    graph = StateGraph(AgentGuardState)

    def instrument(name):
        node = getattr(nodes, name)

        async def run(state):
            service.emit(state["run_id"], "node_started", node=name)
            update = await node(state)
            service.emit(state["run_id"], "node_completed", node=name)
            return update

        return run

    stages = (
        "validate_request",
        "load_analysis_context",
        "supervisor_planner",
        "dispatch_agents",
        "specialist_worker",
        "aggregate_results",
        "evidence_validator",
        "risk_assessment",
        "review_agent",
        "targeted_reanalysis",
        "pause_for_review",
        "finalize_report",
        "handle_failure",
    )
    for name in stages:
        node = (
            getattr(nodes, name)
            if name in {"specialist_worker", "pause_for_review"}
            else instrument(name)
        )
        graph.add_node(name, node)
    graph.add_edge(START, "validate_request")
    graph.add_edge("validate_request", "load_analysis_context")
    graph.add_edge("load_analysis_context", "supervisor_planner")
    graph.add_conditional_edges(
        "supervisor_planner",
        lambda state: "dispatch_agents" if state.get("tasks") else "handle_failure",
        ["dispatch_agents", "handle_failure"],
    )
    graph.add_conditional_edges(
        "dispatch_agents", nodes.dispatch, ["specialist_worker", "aggregate_results"]
    )
    graph.add_edge("specialist_worker", "aggregate_results")
    graph.add_edge("aggregate_results", "evidence_validator")
    graph.add_edge("evidence_validator", "risk_assessment")
    graph.add_edge("risk_assessment", "review_agent")
    graph.add_conditional_edges(
        "review_agent",
        nodes.after_review,
        ["targeted_reanalysis", "pause_for_review", "finalize_report"],
    )
    graph.add_edge("targeted_reanalysis", "dispatch_agents")
    graph.add_conditional_edges(
        "pause_for_review",
        nodes.after_pause,
        ["targeted_reanalysis", "finalize_report"],
    )
    graph.add_edge("finalize_report", END)
    graph.add_edge("handle_failure", END)
    return graph.compile(checkpointer=checkpointer)
