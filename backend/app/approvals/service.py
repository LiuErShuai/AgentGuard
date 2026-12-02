from contextlib import contextmanager
from datetime import UTC, timedelta
from hashlib import sha256
from uuid import uuid4

from sqlalchemy import func, inspect, select, text

from app.approvals.audit import append_event, notify
from app.approvals.policy import (
    CREATE,
    MANAGE,
    RANK,
    PolicyRegistry,
    ReviewDirectory,
    denied,
)
from app.core.exceptions import AppError
from app.models.approval import (
    ApprovalAssignment,
    ApprovalAudit,
    ApprovalDecision,
    ApprovalDelegation,
    ApprovalPolicy,
    ApprovalRequest,
    ApprovalRevision,
    ApprovalStep,
)
from app.models.project import utc_now
from app.models.remediation import RemediationSession
from app.models.risk import RiskReportRecord
from app.risk_engine.schemas import RiskAnalysisReport

OPEN = {"PENDING", "IN_REVIEW"}
TERMINAL = {"APPROVED", "REJECTED", "NEEDS_REVISION", "CANCELLED", "EXPIRED", "BLOCKED"}
TRANSITIONS = {
    "PENDING": {"IN_REVIEW", "APPROVED", "CANCELLED", "EXPIRED", "BLOCKED"},
    "IN_REVIEW": {"APPROVED", "REJECTED", "NEEDS_REVISION", "CANCELLED", "EXPIRED"},
}


def conflict(code="APPROVAL_CONFLICT", message="当前审批状态不允许此操作。"):
    return AppError(code, message, 409)


def not_found():
    return AppError("APPROVAL_NOT_FOUND", "审批不存在或不在授权范围内。", 404)


def iso(value):
    return value.isoformat() + "Z"


def summary(row):
    return {
        **{
            key: getattr(row, key)
            for key in (
                "id",
                "project_id",
                "comparison_id",
                "workflow_run_id",
                "assessment_id",
                "report_id",
                "report_version",
                "report_hash",
                "commit_sha",
                "requested_by",
                "operation",
                "risk",
                "status",
                "version",
                "replaces",
                "policy",
                "checkpoint_status",
            )
        },
        "expires_at": iso(row.expires_at),
        "created_at": iso(row.created_at),
    }


def transition(session, row, status, actor, action, data=None):
    old = row.status
    if status not in TRANSITIONS.get(old, set()):
        raise conflict()
    row.status = status
    append_event(
        session, row.project_id, actor, action, row=row, previous_status=old, data=data
    )
    if status in TERMINAL:
        notify(session, row, [row.requested_by], action)


class ApprovalEngine:
    def __init__(self, database, settings, risk):
        self.database, self.settings, self.risk = database, settings, risk
        self.directory = ReviewDirectory(settings)
        self.policies = PolicyRegistry(settings)

    def ready(self, session):
        if not self.settings.agentguard_approval_enabled or not inspect(
            session.connection()
        ).has_table("approval_requests"):
            raise AppError("APPROVAL_UNAVAILABLE", "审批服务未启用或尚未迁移。", 503)

    @contextmanager
    def transaction(self):
        with self.database.session() as session:
            session.execute(text("BEGIN IMMEDIATE"))
            self.ready(session)
            yield session
            session.commit()

    @staticmethod
    def assignments(session, row):
        return list(
            session.scalars(
                select(ApprovalAssignment)
                .where(
                    ApprovalAssignment.approval_id == row.id,
                    ApprovalAssignment.active.is_(True),
                )
                .order_by(ApprovalAssignment.id)
            )
        )

    def visible(self, session, row, actor):
        roles = self.directory.roles(actor, row.project_id)
        if not roles:
            return False
        if actor == row.requested_by or roles & (MANAGE | {"AUDITOR", "VIEWER"}):
            return True
        return any(
            item.reviewer_id == actor for item in self.assignments(session, row)
        ) or any(
            item.delegate_id == actor for item in self.active_delegations(session, row)
        )

    def owned(self, session, ident, actor):
        self.ready(session)
        row = session.get(ApprovalRequest, str(ident))
        if row is None or not self.visible(session, row, actor):
            raise not_found()
        return row

    def policy_users(self, row, requested):
        available = self.directory.eligible(
            row.project_id, row.policy, row.requested_by
        )
        if requested and (
            len(set(requested)) != len(requested)
            or not set(requested) <= set(available)
        ):
            raise denied()
        limit = self.settings.agentguard_approval_max_reviewers
        users = list(requested or available[:limit])
        if row.policy["mode"] != "QUORUM":
            users = (
                users[: row.policy["required_approvals"]] if not requested else users
            )
            if len(users) > row.policy["required_approvals"]:
                raise AppError(
                    "APPROVAL_ASSIGNMENT_COUNT", "顺序和并行审批人数必须匹配策略。", 422
                )
        return users[:limit]

    def steps(self, session, row, users, *, previous_users=()):
        sequential = row.policy["mode"] == "SEQUENTIAL"
        for idx, group in enumerate(
            [[user] for user in users] if sequential else [users], 1
        ):
            step = session.scalar(
                select(ApprovalStep).where(
                    ApprovalStep.approval_id == row.id,
                    ApprovalStep.ordinal == idx,
                )
            )
            if not step:
                step = ApprovalStep(approval_id=row.id, ordinal=idx)
                session.add(step)
            step.required = 1 if sequential else row.policy["required_approvals"]
            step.status = "ACTIVE" if idx == 1 else "WAITING"
            session.flush()
            for actor in group:
                item = session.scalar(
                    select(ApprovalAssignment).where(
                        ApprovalAssignment.approval_id == row.id,
                        ApprovalAssignment.reviewer_id == actor,
                    )
                )
                if item:
                    item.step_id, item.active = step.id, True
                else:
                    session.add(
                        ApprovalAssignment(
                            approval_id=row.id,
                            step_id=step.id,
                            reviewer_id=actor,
                            active=True,
                        )
                    )
        notify(
            session,
            row,
            users,
            "APPROVAL_ASSIGNED",
            str(uuid4()) if previous_users else "initial",
        )

    def report(self, session, row):
        record = session.get(RiskReportRecord, row.report_id)
        latest = session.scalar(
            select(func.max(RiskReportRecord.version)).where(
                RiskReportRecord.assessment_id == row.assessment_id
            )
        )
        if (
            record is None
            or latest != row.report_version
            or record.version != row.report_version
            or (sha256(record.json_body.encode()).hexdigest() != row.report_hash)
        ):
            raise conflict(
                "APPROVAL_STALE_REPORT", "报告已变化，请对新版本重新发起审批。"
            )
        return record

    def revision_report(self, ident, actor, owner, payload):
        with self.database.session() as session:
            row = self.owned(session, ident, actor)
            if row.requested_by != actor:
                self.directory.require(actor, row.project_id, MANAGE)
            if row.status != "NEEDS_REVISION":
                raise conflict()
            assessment = self.risk.owned(session, payload.assessment_id, owner)
            if (
                assessment.project_id,
                assessment.comparison_id,
                assessment.commit_sha,
            ) != (row.project_id, row.comparison_id, row.commit_sha):
                raise conflict(
                    "APPROVAL_REVISION_SCOPE", "修订评估必须属于同一项目、比较及提交。"
                )
            extra = session.scalar(
                select(ApprovalDecision.id).where(
                    ApprovalDecision.approval_id == row.id,
                    ApprovalDecision.decision == "REQUEST_ADDITIONAL_ANALYSIS",
                )
            )
            if extra and assessment.id == row.assessment_id:
                raise conflict(
                    "APPROVAL_NEW_ASSESSMENT_REQUIRED", "请先完成补充分析并生成新评估。"
                )
        result = self.risk.create_report(
            payload.assessment_id, owner, revision_key=ident
        )
        with self.transaction() as session:
            row = self.owned(session, ident, actor)
            recorded = session.scalar(
                select(ApprovalAudit.id)
                .where(
                    ApprovalAudit.approval_id == row.id,
                    ApprovalAudit.action == "APPROVAL_REVISION_REPORT",
                    ApprovalAudit.data["report_id"].as_string() == str(result.id),
                )
                .limit(1)
            )
            if not recorded:
                append_event(
                    session,
                    row.project_id,
                    actor,
                    "APPROVAL_REVISION_REPORT",
                    row=row,
                    data={
                        "report_id": str(result.id),
                        "report_version": result.version,
                    },
                )
        return result

    def create(self, payload, actor, owner, *, binding=None):
        with self.transaction() as session:
            report = self.risk.report_owned(session, payload.report_id, owner)
            content = RiskAnalysisReport.model_validate_json(report.json_body)
            item = content.assessment
            self.directory.require(actor, item.project_id, CREATE)
            source = self.risk.owned(session, item.id, owner)
            if (
                (
                    source.project_id,
                    source.comparison_id,
                    source.commit_sha,
                    source.workflow_run_id,
                )
                != (
                    item.project_id,
                    item.comparison_id,
                    item.commit_sha,
                    str(item.workflow_run_id),
                )
                or report.assessment_id != str(item.id)
                or content.report_id != payload.report_id
                or content.report_version != report.version
            ):
                raise conflict("APPROVAL_REPORT_SCOPE", "报告快照范围不一致。")
            prior = (
                self.owned(session, payload.replaces, actor)
                if payload.replaces
                else None
            )
            if prior and (
                prior.status not in {"NEEDS_REVISION", "EXPIRED", "BLOCKED"}
                or prior.project_id != item.project_id
                or prior.comparison_id != item.comparison_id
                or prior.commit_sha != item.commit_sha
                or prior.operation != payload.operation
                or (prior.status == "NEEDS_REVISION" and prior.report_id == report.id)
            ):
                raise conflict(
                    "APPROVAL_INVALID_REVISION", "请选择同一提交的新报告版本。"
                )
            prior_version = 1
            if prior:
                old_on_report = (
                    session.scalar(
                        select(func.max(ApprovalRequest.version)).where(
                            ApprovalRequest.report_id == report.id,
                            ApprovalRequest.operation == payload.operation,
                        )
                    )
                    or 0
                )
                prior_version = max(prior.version, old_on_report) + 1
                successor = session.scalar(
                    select(ApprovalRequest).where(ApprovalRequest.replaces == prior.id)
                )
                if successor:
                    return summary(successor)
            elif binding is not None:
                approvals = list(
                    session.scalars(
                        select(ApprovalRequest)
                        .where(
                            ApprovalRequest.report_id == report.id,
                            ApprovalRequest.operation == payload.operation,
                        )
                        .order_by(ApprovalRequest.version.desc())
                    )
                )
                for existing in approvals:
                    if (
                        existing.snapshot.get("remediation") == binding
                        and existing.status
                        not in {"EXPIRED", "CANCELLED", "REJECTED", "BLOCKED"}
                        and existing.expires_at > utc_now()
                    ):
                        if not self.visible(session, existing, actor):
                            raise denied()
                        return summary(existing)
                prior_version = approvals[0].version + 1 if approvals else 1
            else:
                existing = session.scalar(
                    select(ApprovalRequest)
                    .where(
                        ApprovalRequest.report_id == report.id,
                        ApprovalRequest.operation == payload.operation,
                    )
                    .order_by(ApprovalRequest.version.desc())
                    .limit(1)
                )
                if existing:
                    if not self.visible(session, existing, actor):
                        raise denied()
                    return summary(existing)
            evidence = {
                proof.evidence_id: proof
                for proof in item.result.evidence
                if proof.project_id == item.project_id
                and proof.commit_sha == item.commit_sha
            }
            levels = [
                item.severity,
                *[entry.score.severity for entry in item.result.findings],
            ]
            if any("SEC-001" in entry.rule_ids for entry in item.result.findings):
                levels.append("HIGH")
            # Keep concrete high or critical ratings when candidates are unknown.
            risk = (
                "CRITICAL"
                if "CRITICAL" in levels
                else "HIGH"
                if "HIGH" in levels
                else max(levels, key=RANK.__getitem__)
            )
            policy = self.policies.options(
                session, item.project_id, risk, payload.operation
            )
            if binding is not None:
                policy = {**policy, "allow_self_approval": False}
            admissible = [
                entry
                for entry in item.result.findings
                if set(entry.evidence_refs) <= evidence.keys()
            ]
            critical_valid = (
                bool(evidence)
                and len({proof.source_type for proof in evidence.values()}) >= 2
                and (
                    all(
                        bool(entry.evidence_refs) and entry in admissible
                        for entry in item.result.findings
                        if entry.score.severity == "CRITICAL"
                    )
                )
            )
            row = ApprovalRequest(
                id=str(uuid4()),
                project_id=item.project_id,
                comparison_id=item.comparison_id,
                workflow_run_id=str(item.workflow_run_id),
                assessment_id=str(item.id),
                report_id=report.id,
                report_version=report.version,
                report_hash=sha256(report.json_body.encode()).hexdigest(),
                commit_sha=item.commit_sha,
                requested_by=actor,
                operation=payload.operation,
                risk=risk,
                status="PENDING",
                version=prior_version,
                replaces=prior.id if prior else None,
                policy=policy,
                expires_at=utc_now() + timedelta(minutes=policy["timeout_minutes"]),
                snapshot={
                    **({"remediation": binding} if binding is not None else {}),
                    "project_name": item.project_name,
                    "summary": content.executive_summary,
                    "confidence": item.confidence,
                    "limitations": item.result.limitations,
                    "critical_valid": critical_valid,
                    "findings": [entry.model_dump(mode="json") for entry in admissible],
                    "evidence": [
                        proof.model_dump(mode="json") for proof in evidence.values()
                    ],
                },
            )
            self.report(session, row)
            selected = self.policy_users(row, payload.reviewers)
            session.add(row)
            session.flush()
            append_event(
                session,
                row.project_id,
                actor,
                "APPROVAL_CREATED",
                row=row,
                data={
                    "policy_id": policy["id"],
                    "policy_version": policy["version"],
                    "report_version": row.report_version,
                },
            )
            notify(session, row, [actor], "APPROVAL_CREATED")
            if prior:
                for revision in session.scalars(
                    select(ApprovalRevision).where(
                        ApprovalRevision.approval_id == prior.id
                    )
                ):
                    revision.successor_id = row.id
            if risk == "CRITICAL" and not critical_valid:
                transition(
                    session,
                    row,
                    "BLOCKED",
                    actor,
                    "APPROVAL_BLOCKED",
                    {"reason": "insufficient_critical_evidence"},
                )
            elif policy["auto"]:
                transition(
                    session,
                    row,
                    "APPROVED",
                    "system",
                    "APPROVAL_APPROVED",
                    {"automatic": True},
                )
            elif len(selected) < policy["required_approvals"]:
                transition(
                    session,
                    row,
                    "BLOCKED",
                    actor,
                    "APPROVAL_BLOCKED",
                    {"reason": "no_eligible_reviewers"},
                )
            else:
                self.steps(session, row, selected)
                append_event(
                    session,
                    row.project_id,
                    actor,
                    "APPROVAL_ASSIGNED",
                    row=row,
                    data={"reviewers": selected},
                )
            return summary(row)

    def active_delegations(self, session, row):
        now = utc_now()
        return list(
            session.scalars(
                select(ApprovalDelegation).where(
                    ApprovalDelegation.approval_id == row.id,
                    ApprovalDelegation.revoked.is_(False),
                    ApprovalDelegation.starts_at <= now,
                    ApprovalDelegation.ends_at > now,
                )
            )
        )

    def pending(self, row):
        if row.status not in OPEN:
            raise conflict()
        if row.expires_at <= utc_now():
            raise conflict("APPROVAL_DEADLINE", "审批期限已过。")

    def reviewer_slot(self, session, row, actor):
        self.directory.require(actor, row.project_id, set(row.policy["reviewer_roles"]))
        if not row.policy["allow_self_approval"] and actor == row.requested_by:
            raise denied()
        assignments = {
            item.reviewer_id: item for item in self.assignments(session, row)
        }
        if actor in assignments:
            slot = assignments[actor]
        else:
            sources = [
                item
                for item in self.active_delegations(session, row)
                if item.delegate_id == actor
            ]
            eligible = self.directory.eligible(
                row.project_id, row.policy, row.requested_by
            )
            slot = (
                assignments.get(sources[0].reviewer_id)
                if len(sources) == 1 and sources[0].reviewer_id in eligible
                else None
            )
        if slot is None:
            raise denied()
        step = session.get(ApprovalStep, slot.step_id)
        if step.status != "ACTIVE":
            raise conflict("APPROVAL_STEP_INACTIVE", "此审批步骤尚未开放。")
        return slot, step

    def protect(self, payload):
        self.risk.llm.guard_text(payload.model_dump_json())

    def decision(self, ident, actor, payload):
        self.protect(payload)
        with self.transaction() as session:
            row = self.owned(session, ident, actor)
            data = payload.model_dump(mode="json")
            past = session.scalar(
                select(ApprovalDecision).where(
                    ApprovalDecision.approval_id == row.id,
                    ApprovalDecision.actor_id == actor,
                    ApprovalDecision.subject == "",
                )
            )
            if past and past.data == data:
                return summary(row)
            if past:
                raise conflict("APPROVAL_DUPLICATE_DECISION", "已提交过决定。")
            self.pending(row)
            self.report(session, row)
            if binding := row.snapshot.get("remediation"):
                task = session.get(RemediationSession, binding["session_id"])
                if (
                    not task
                    or task.status == "CANCELLED"
                    or task.current.get(f"approval_{binding['stage']}") != row.id
                ):
                    raise conflict(
                        "APPROVAL_STALE_REMEDIATION", "授权的修复版本已失效。"
                    )
            slot, step = self.reviewer_slot(session, row, actor)
            if session.scalar(
                select(ApprovalDecision.id).where(
                    ApprovalDecision.approval_id == row.id,
                    ApprovalDecision.reviewer_id == slot.reviewer_id,
                    ApprovalDecision.subject == "",
                )
            ):
                raise conflict("APPROVAL_DUPLICATE_DECISION", "此审批席位已有决定。")
            allowed = {item["finding_id"] for item in row.snapshot["findings"]}
            if not set(payload.selected_findings) <= allowed:
                raise AppError("APPROVAL_FINDING_SCOPE", "风险条目不属于此报告。", 422)
            if row.status == "PENDING":
                transition(session, row, "IN_REVIEW", actor, "APPROVAL_STARTED")
            decision = ApprovalDecision(
                approval_id=row.id,
                step_id=step.id,
                actor_id=actor,
                reviewer_id=slot.reviewer_id,
                subject="",
                decision=payload.decision,
                data=data,
            )
            session.add(decision)
            session.flush()
            append_event(
                session,
                row.project_id,
                actor,
                "APPROVAL_DECISION_SUBMITTED",
                row=row,
                data={
                    "decision": payload.decision,
                    "decision_id": decision.id,
                    "reviewer": slot.reviewer_id,
                },
            )
            self.apply_decision(session, row, actor, step, decision)
            return summary(row)

    def apply_decision(self, session, row, actor, step, decision):
        if decision.decision.startswith("REQUEST_"):
            session.add(
                ApprovalRevision(
                    approval_id=row.id,
                    decision_id=decision.id,
                    requested_by=actor,
                    data=decision.data,
                )
            )
            transition(session, row, "NEEDS_REVISION", actor, "REVISION_REQUESTED")
            return
        if decision.decision == "REJECT" and row.policy["veto_on_rejection"]:
            transition(session, row, "REJECTED", actor, "APPROVAL_REJECTED")
            return
        votes = list(
            session.scalars(
                select(ApprovalDecision.decision).where(
                    ApprovalDecision.step_id == step.id,
                    ApprovalDecision.subject == "",
                )
            )
        )
        yes = votes.count("APPROVE")
        slots = sum(item.step_id == step.id for item in self.assignments(session, row))
        if yes >= step.required:
            step.status = "COMPLETED"
            append_event(
                session,
                row.project_id,
                actor,
                "APPROVAL_STEP_COMPLETED",
                row=row,
                data={"ordinal": step.ordinal},
            )
            following = session.scalar(
                select(ApprovalStep).where(
                    ApprovalStep.approval_id == row.id,
                    ApprovalStep.ordinal == step.ordinal + 1,
                )
            )
            if following:
                following.status = "ACTIVE"
                notify(
                    session,
                    row,
                    [
                        item.reviewer_id
                        for item in self.assignments(session, row)
                        if item.step_id == following.id
                    ],
                    "APPROVAL_STEP_ACTIVE",
                    following.ordinal,
                )
            else:
                transition(session, row, "APPROVED", actor, "APPROVAL_APPROVED")
        elif yes + slots - len(votes) < step.required:
            transition(
                session,
                row,
                "REJECTED",
                actor,
                "APPROVAL_REJECTED",
                {"reason": "quorum_unreachable"},
            )

    def review(self, ident, finding_id, actor, payload):
        self.protect(payload)
        with self.transaction() as session:
            row = self.owned(session, ident, actor)
            self.pending(row)
            self.report(session, row)
            slot, step = self.reviewer_slot(session, row, actor)
            finding = next(
                (
                    item
                    for item in row.snapshot["findings"]
                    if item["finding_id"] == finding_id
                ),
                None,
            )
            if not finding or not set(payload.evidence_refs) <= set(
                finding["evidence_refs"]
            ):
                raise not_found()
            previous = session.scalar(
                select(ApprovalDecision).where(
                    ApprovalDecision.approval_id == row.id,
                    ApprovalDecision.subject == finding_id,
                    ApprovalDecision.reviewer_id == slot.reviewer_id,
                )
            )
            if previous:
                if previous.actor_id == actor and previous.data == payload.model_dump():
                    return summary(row)
                raise conflict()
            if row.status == "PENDING":
                transition(session, row, "IN_REVIEW", actor, "APPROVAL_STARTED")
            decision = ApprovalDecision(
                approval_id=row.id,
                step_id=step.id,
                actor_id=actor,
                reviewer_id=slot.reviewer_id,
                subject=finding_id,
                decision=payload.action,
                data=payload.model_dump(),
            )
            session.add(decision)
            append_event(
                session,
                row.project_id,
                actor,
                "FINDING_" + payload.action,
                row=row,
                data={"finding_id": finding_id},
            )
            return summary(row)

    def cancel(self, ident, actor, payload):
        self.protect(payload)
        with self.transaction() as session:
            row = self.owned(session, ident, actor)
            self.pending(row)
            if actor != row.requested_by:
                self.directory.require(actor, row.project_id, MANAGE)
            transition(
                session,
                row,
                "CANCELLED",
                actor,
                "APPROVAL_CANCELLED",
                {"reason": payload.reason},
            )
            return summary(row)

    def assign(self, ident, actor, payload):
        self.protect(payload)
        with self.transaction() as session:
            row = self.owned(session, ident, actor)
            self.directory.require(actor, row.project_id, MANAGE)
            self.pending(row)
            self.report(session, row)
            if session.scalar(
                select(ApprovalDecision.id)
                .where(ApprovalDecision.approval_id == row.id)
                .limit(1)
            ):
                raise conflict(
                    "APPROVAL_ASSIGNMENT_LOCKED",
                    "已有审批记录，请通过修订或重新申请变更分配。",
                )
            selected = self.policy_users(row, payload.reviewers)
            if len(selected) < row.policy["required_approvals"]:
                raise conflict("APPROVAL_REVIEWERS_INSUFFICIENT", "审批人数量不足。")
            prior = self.assignments(session, row)
            old = [item.reviewer_id for item in prior]
            for item in prior:
                item.active = False
            for item in session.scalars(
                select(ApprovalDelegation).where(
                    ApprovalDelegation.approval_id == row.id,
                    ApprovalDelegation.revoked.is_(False),
                )
            ):
                item.revoked = True
            self.steps(session, row, selected, previous_users=old)
            append_event(
                session,
                row.project_id,
                actor,
                "APPROVAL_REASSIGNED",
                row=row,
                data={"old": old, "new": selected, "reason": payload.reason},
            )
            return summary(row)

    def delegate(self, actor, payload):
        if not self.settings.agentguard_approval_allow_delegation:
            raise denied()
        if payload.starts_at.utcoffset() is None or payload.ends_at.utcoffset() is None:
            raise AppError(
                "APPROVAL_DELEGATION_TIMEZONE", "委托时间需要明确时区。", 422
            )
        start, end = [
            value.astimezone(UTC).replace(tzinfo=None)
            for value in (payload.starts_at, payload.ends_at)
        ]
        with self.transaction() as session:
            row = self.owned(session, payload.approval_id, actor)
            self.pending(row)
            if (
                row.project_id != payload.project_id
                or not start < end <= row.expires_at
                or end <= utc_now()
            ):
                raise conflict(
                    "APPROVAL_DELEGATION_SCOPE", "委托时间或项目与任务不匹配。"
                )
            assigned = {item.reviewer_id for item in self.assignments(session, row)}
            eligible = self.directory.eligible(
                row.project_id, row.policy, row.requested_by
            )
            if (
                actor not in assigned & set(eligible)
                or payload.delegate_id in assigned
                or payload.delegate_id not in eligible
            ):
                raise denied()
            overlap = session.scalar(
                select(ApprovalDelegation.id).where(
                    ApprovalDelegation.approval_id == row.id,
                    ApprovalDelegation.revoked.is_(False),
                    ApprovalDelegation.starts_at < end,
                    ApprovalDelegation.ends_at > start,
                    (ApprovalDelegation.reviewer_id == actor)
                    | (ApprovalDelegation.delegate_id == payload.delegate_id),
                )
            )
            if overlap:
                raise conflict()
            entry = ApprovalDelegation(
                approval_id=row.id,
                project_id=row.project_id,
                reviewer_id=actor,
                delegate_id=payload.delegate_id,
                starts_at=start,
                ends_at=end,
            )
            session.add(entry)
            session.flush()
            append_event(
                session,
                row.project_id,
                actor,
                "APPROVAL_DELEGATED",
                row=row,
                data={"delegate": payload.delegate_id, "delegation_id": entry.id},
            )
            notify(
                session, row, [payload.delegate_id], "APPROVAL_DELEGATED", str(entry.id)
            )
            return {"id": entry.id}

    def revoke(self, ident, actor):
        with self.transaction() as session:
            entry = session.get(ApprovalDelegation, ident)
            if not entry:
                raise not_found()
            row = self.owned(session, entry.approval_id, actor)
            if actor != entry.reviewer_id:
                self.directory.require(actor, row.project_id, MANAGE)
            if not entry.revoked:
                entry.revoked = True
                append_event(
                    session,
                    row.project_id,
                    actor,
                    "APPROVAL_DELEGATION_REVOKED",
                    row=row,
                    data={"delegation_id": ident},
                )
            return {"id": ident, "revoked": True}

    def maintenance(self):
        with self.transaction() as session:
            now = utc_now()
            rows = list(
                session.scalars(
                    select(ApprovalRequest)
                    .where(
                        ApprovalRequest.status.in_(OPEN),
                        ApprovalRequest.expires_at <= now + timedelta(hours=1),
                    )
                    .order_by(ApprovalRequest.expires_at)
                    .limit(100)
                )
            )
            for row in rows:
                if row.expires_at <= now:
                    if self.settings.agentguard_approval_auto_expire:
                        transition(
                            session, row, "EXPIRED", "system", "APPROVAL_EXPIRED"
                        )
                elif self.settings.agentguard_approval_reminder_enabled:
                    notify(
                        session,
                        row,
                        [item.reviewer_id for item in self.assignments(session, row)],
                        "APPROVAL_REMINDER",
                    )

    def change_policy(self, actor, payload, *, current=None, enabled=True):
        self.protect(payload)
        self.policies.validate(payload)
        with self.transaction() as session:
            self.directory.require(actor, payload.project_id, MANAGE)
            if current:
                prior = session.get(ApprovalPolicy, str(current))
                if (
                    not prior
                    or prior.project_id != payload.project_id
                    or prior.risk != payload.risk
                ):
                    raise not_found()
            last = (
                session.scalar(
                    select(func.max(ApprovalPolicy.version)).where(
                        ApprovalPolicy.project_id == payload.project_id,
                        ApprovalPolicy.risk == payload.risk,
                    )
                )
                or 0
            )
            if current and prior.version != last:
                raise conflict("APPROVAL_POLICY_SUPERSEDED", "请选择最新版策略。")
            for row in session.scalars(
                select(ApprovalPolicy).where(
                    ApprovalPolicy.project_id == payload.project_id,
                    ApprovalPolicy.risk == payload.risk,
                    ApprovalPolicy.enabled.is_(True),
                )
            ):
                row.enabled = False
            entry = ApprovalPolicy(
                id=str(uuid4()),
                project_id=payload.project_id,
                risk=payload.risk,
                version=last + 1,
                enabled=enabled,
                options=payload.model_dump(),
            )
            session.add(entry)
            append_event(
                session,
                payload.project_id,
                actor,
                "APPROVAL_POLICY_CHANGED",
                data={"policy": entry.id, "version": entry.version, "enabled": enabled},
            )
            return {
                "id": entry.id,
                "version": entry.version,
                "enabled": enabled,
                **entry.options,
            }
