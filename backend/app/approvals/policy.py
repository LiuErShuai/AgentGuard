import hmac
from hashlib import sha256

from sqlalchemy import select

from app.approvals.schemas import PolicyInput
from app.core.exceptions import AppError
from app.models.approval import ApprovalPolicy

REVIEW = {"REVIEWER", "SECURITY_REVIEWER", "APPROVER"}
MANAGE = {"ADMIN", "PROJECT_OWNER"}
CREATE = MANAGE | {"DEVELOPER"}
RANK = {"LOW": 0, "MEDIUM": 1, "HIGH": 2, "UNKNOWN": 3, "CRITICAL": 4}


def denied():
    return AppError("APPROVAL_DENIED", "当前身份无权操作此审批。", 403)


class ReviewDirectory:
    def __init__(self, settings):
        self.users = {
            row.user_id: row for row in settings.agentguard_approval_principals
        }

    def authenticate(self, token):
        if not token or len(token) < 40 or len(token) > 256 or not token.isascii():
            raise AppError("APPROVAL_AUTH_REQUIRED", "请提供已配置的审批凭据。", 401)
        digest = sha256(token.encode("ascii")).hexdigest()
        for user in self.users.values():
            if hmac.compare_digest(digest, user.token_hash) and user.active:
                return user.user_id
        raise AppError("APPROVAL_AUTH_REQUIRED", "审批凭据无效或身份已停用。", 401)

    def roles(self, actor, project):
        user = self.users.get(actor)
        return set(user.projects.get(project, [])) if user and user.active else set()

    def projects(self, actor):
        return (
            set(self.users[actor].projects)
            if actor in self.users and self.users[actor].active
            else set()
        )

    def require(self, actor, project, roles):
        if not self.roles(actor, project) & roles:
            raise denied()

    def eligible(self, project, snapshot, requester):
        return [
            user
            for user in sorted(self.users)
            if self.roles(user, project) & set(snapshot["reviewer_roles"])
            and (snapshot["allow_self_approval"] or requester != user)
        ]


class PolicyRegistry:
    def __init__(self, settings):
        self.settings = settings

    def options(self, session, project, risk, operation):
        policy = session.scalar(
            select(ApprovalPolicy)
            .where(
                ApprovalPolicy.project_id == project,
                ApprovalPolicy.risk == risk,
                ApprovalPolicy.enabled.is_(True),
            )
            .order_by(ApprovalPolicy.version.desc())
            .limit(1)
        )
        if policy:
            context = {
                **PolicyInput.model_validate(policy.options).model_dump(),
                "id": policy.id,
                "version": policy.version,
            }
        else:
            context = PolicyInput(
                project_id=project,
                name=f"{risk} 默认策略",
                risk=risk,
                mode="PARALLEL",
                required_approvals=2 if risk == "CRITICAL" else 1,
                reviewer_roles=["SECURITY_REVIEWER", "APPROVER"]
                if risk in {"HIGH", "CRITICAL"}
                else sorted(REVIEW),
                timeout_minutes=self.settings.agentguard_approval_default_timeout,
            ).model_dump()
            context.update(id=f"default-{risk.lower()}", version=1)
        context["auto"] = (
            risk == "LOW" and operation == "REVIEW_RESULT" and policy is None
        )
        return context

    def validate(self, options):
        if (
            options.required_approvals > self.settings.agentguard_approval_max_reviewers
            or (
                options.mode == "SEQUENTIAL"
                and options.required_approvals
                > self.settings.agentguard_approval_max_steps
            )
        ):
            raise AppError(
                "APPROVAL_POLICY_LIMIT", "策略超出审批人或步骤数量上限。", 422
            )
