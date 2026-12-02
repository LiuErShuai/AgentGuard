from collections.abc import Callable
from dataclasses import dataclass
from time import perf_counter

from app.risk_engine.context import RiskContext
from app.risk_engine.schemas import Category, RuleExecution, RuleOptions, SeedFinding


@dataclass(frozen=True)
class RuleMatch:
    reason: str
    findings: tuple[SeedFinding, ...] = ()
    available: bool = True


@dataclass(frozen=True)
class BaseRiskRule:
    rule_id: str
    name: str
    category: Category
    evaluator: Callable[[RiskContext, RuleOptions], RuleMatch]
    version: str = "1.0"

    def evaluate(self, context, options):
        return self.evaluator(context, options)


def rule_finding(
    rule_id,
    category,
    title,
    reason,
    refs,
    *,
    file=None,
    symbol=None,
    suffix="",
    candidate=False,
):
    return SeedFinding(
        title=title,
        category=category,
        description=reason,
        semantic_key=f"{rule_id}:{suffix}",
        evidence_refs=list(dict.fromkeys(refs)),
        affected_files=[file] if file else [],
        affected_symbols=[symbol] if symbol else [],
        rule_ids=[rule_id],
        candidate=candidate,
        source_agents=["deterministic_rule"],
    )


def change_scope(ctx, options):
    if not ctx.git_complete:
        return RuleMatch("比较统计或文件清单不完整。", available=False)
    files = ctx.git.get("total_files", 0)
    lines = ctx.git.get("total_additions", 0) + ctx.git.get("total_deletions", 0)
    modules = ctx.git.get("modules", 0)
    values = (files, lines, modules)
    limits = (options.change_files, options.change_lines, options.change_modules)
    hits = sum(
        value >= threshold for value, threshold in zip(values, limits, strict=True)
    )
    reason = (
        f"比较统计为 {files} 个文件、{lines} 行、{modules} 个 Python 模块，"
        f"达到 {hits} 项阈值。"
    )
    if not hits:
        return RuleMatch(reason)
    finding = rule_finding(
        "CHANGE-001", "LOGIC_CHANGE", "变更范围需要复核", reason, [ctx.comparison_ref]
    )
    return RuleMatch(reason, (finding,))


def dependency_impact(ctx, options):
    if not ctx.dependency:
        return RuleMatch("目标提交的依赖记录缺失。", available=False)
    data = ctx.dependency
    actual = data["direct"] + data["transitive"]
    reason = (
        f"目标快照含 {data['direct']} 个直接影响、{data['transitive']} 个传递影响，"
        f"另有 {data['candidate']} 个候选影响。"
    )
    if actual < options.dependent_nodes and data["cycle_delta"] <= 0:
        return RuleMatch(reason)
    refs = [ctx.dependency_ref, *[item["ref"] for item in ctx.impacts[:8]]]
    finding = rule_finding(
        "DEP-001", "DEPENDENCY_IMPACT", "静态依赖影响达到阈值", reason, refs
    )
    return RuleMatch(reason, (finding,))


SENSITIVE_SEGMENTS = {
    "auth",
    "authentication",
    "authorization",
    "permission",
    "permissions",
    "crypto",
    "password",
    "token",
    "security",
    "uploads",
}
SENSITIVE_OPERATIONS = {
    "verify_token",
    "check_permission",
    "hash_password",
    "verify_password",
    "execute",
    "executemany",
    "loads",
    "unpickle",
    "upload",
    "resolve",
    "encrypt",
    "decrypt",
}


def security_sensitive(ctx, _options):
    files = {row["path"]: row["ref"] for row in ctx.files}
    findings = []
    for row in ctx.symbols:
        path = row["path"]
        matched_area = bool(
            SENSITIVE_SEGMENTS.intersection(path.lower().replace(".", "/").split("/"))
        )
        matched_operation = any(
            call.rsplit(".", 1)[-1] in SENSITIVE_OPERATIONS for call in row["calls"]
        )
        if (
            path in files
            and (matched_area or matched_operation)
            and (
                row["body_changed"]
                or row["signature_changed"]
                or row["change"] in {"added", "removed", "deleted"}
                or matched_operation
            )
        ):
            reason = "Git 变更与 AST 结构改动共同指向需人工复核的安全敏感区域。"
            findings.append(
                rule_finding(
                    "SEC-001",
                    "SECURITY_CHANGE",
                    "安全敏感区域发生变更",
                    reason,
                    [files[path], row["ref"]],
                    file=path,
                    symbol=row["symbol"],
                    suffix="sensitivity",
                    candidate=True,
                )
            )
    reason = "已结合 Git 路径、AST 结构差异与操作类别筛查安全敏感区域。"
    return RuleMatch(
        reason, tuple(findings), available=ctx.ast_complete or bool(findings)
    )


def test_gap(ctx, _options):
    if not ctx.test:
        return RuleMatch("上游没有测试影响记录，测试覆盖未知。", available=False)
    refs = ctx.test["evidence_refs"]
    if not refs:
        return RuleMatch("没有可核验的静态测试依据，测试覆盖未知。", available=False)
    reason = "当前记录只有静态测试线索，尚需人工确认关联测试和回归覆盖。"
    return RuleMatch(
        reason,
        (
            rule_finding(
                "TEST-001",
                "TEST_GAP",
                "测试覆盖待确认",
                reason,
                refs,
                candidate=True,
            ),
        ),
    )


def api_change(ctx, _options):
    reason = "已检查目标比较的公开签名、路由装饰器和公共类结构。"
    findings = []
    for row in ctx.symbols:
        name = row["symbol"].rsplit(".", 1)[-1]
        public_contract = not name.startswith("_") and row["kind"] != "module"
        changed = (
            public_contract and (row["signature_changed"] or row["inheritance_changed"])
        ) or (
            row["route"]
            and (
                row["decorators_changed"]
                or row["change"] in {"added", "removed", "deleted"}
            )
        )
        if changed:
            findings.append(
                rule_finding(
                    "API-001",
                    "API_CHANGE",
                    "公共接口结构发生变更",
                    "AST 记录显示公开签名、继承关系或路由结构发生变化，"
                    "需要验证调用方兼容性。",
                    [row["ref"]],
                    file=row["path"],
                    symbol=row["symbol"],
                    suffix="contract",
                )
            )
    return RuleMatch(
        reason, tuple(findings), available=ctx.ast_complete or bool(findings)
    )


def data_change(ctx, _options):
    reason = "已检查历史迁移路径和 AST 数据模型变更。"
    findings = []
    for row in ctx.files:
        parts = row["path"].lower().split("/")
        if "migrations" in parts or ("alembic" in parts and "versions" in parts):
            findings.append(
                rule_finding(
                    "DATA-001",
                    "DATA_CHANGE",
                    "数据库迁移文件发生变化",
                    "历史比较包含数据库迁移文件，需要验证现有数据兼容性和回滚。",
                    [row["ref"]],
                    file=row["path"],
                    suffix="migration",
                )
            )
    for row in ctx.symbols:
        if (
            row["kind"] == "class"
            and row["data_model"]
            and (
                row["members"]
                or row["inheritance_changed"]
                or row["body_changed"]
                or row["change"] in {"added", "removed", "deleted"}
            )
        ):
            findings.append(
                rule_finding(
                    "DATA-001",
                    "DATA_CHANGE",
                    "数据模型结构发生变更",
                    "AST 记录显示数据模型结构变化，需要核对字段语义和消费者兼容性。",
                    [row["ref"]],
                    file=row["path"],
                    symbol=row["symbol"],
                    suffix="model",
                )
            )
    return RuleMatch(
        reason, tuple(findings), available=ctx.ast_complete or bool(findings)
    )


BUILTINS = (
    BaseRiskRule("CHANGE-001", "大范围代码修改", "LOGIC_CHANGE", change_scope),
    BaseRiskRule("DEP-001", "依赖影响", "DEPENDENCY_IMPACT", dependency_impact),
    BaseRiskRule("SEC-001", "安全敏感区域变更", "SECURITY_CHANGE", security_sensitive),
    BaseRiskRule("TEST-001", "测试覆盖待确认", "TEST_GAP", test_gap),
    BaseRiskRule("API-001", "公开接口变更", "API_CHANGE", api_change),
    BaseRiskRule("DATA-001", "数据结构变更", "DATA_CHANGE", data_change),
)


class RuleRegistry:
    def __init__(self, options):
        self.options = RuleOptions.model_validate(options)
        self.rules = {}
        self.disabled = set(self.options.disabled)
        for rule in BUILTINS:
            self.register(rule)

    def register(self, rule):
        if not isinstance(rule, BaseRiskRule) or rule.rule_id in self.rules:
            raise ValueError("Invalid or duplicate rule")
        self.rules[rule.rule_id] = rule

    def unregister(self, rule_id):
        self.rules.pop(rule_id)

    def enable(self, rule_id, enabled):
        self.rules[rule_id]
        if enabled:
            self.disabled.discard(rule_id)
        else:
            self.disabled.add(rule_id)

    def list(self):
        return [
            {
                "rule_id": rule.rule_id,
                "name": rule.name,
                "category": rule.category,
                "rule_version": rule.version,
                "enabled": rule.rule_id not in self.disabled,
            }
            for rule in self.rules.values()
        ]

    def evaluate(self, ctx):
        results, findings = [], []
        for rule in self.rules.values():
            start = perf_counter()
            status = "COMPLETED"
            try:
                if rule.rule_id in self.disabled:
                    status, outcome = "DISABLED", RuleMatch("规则已在配置中停用。")
                else:
                    outcome = rule.evaluate(ctx, self.options)
                    if not outcome.available:
                        status = "UNAVAILABLE"
            except Exception:
                status, outcome = "FAILED", RuleMatch("规则执行失败。")
            findings.extend(outcome.findings)
            item = RuleExecution(
                rule_id=rule.rule_id,
                rule_version=rule.version,
                matched=bool(outcome.findings),
                status=status,
                reason=outcome.reason,
                evidence_refs=sorted(
                    {ref for row in outcome.findings for ref in row.evidence_refs}
                ),
                elapsed_ms=round((perf_counter() - start) * 1000, 3),
            )
            results.append(item)
        return results, findings
