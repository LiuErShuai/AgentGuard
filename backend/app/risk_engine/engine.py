import re
from collections import Counter
from collections.abc import Iterable

import networkx as nx
from pydantic import ValidationError

from app.agents.risk_narrative import unsupported_narrative
from app.agents.schemas import RiskFinding as AgentRiskFinding
from app.risk_engine.context import digest, public_path
from app.risk_engine.schemas import (
    AssessmentResult,
    EvidenceGraph,
    RiskConfidence,
    RiskFinding,
    RiskRecommendation,
    RiskScore,
    SeedFinding,
)

POLICY_VERSION = "1.0"
SEVERITY_ORDER = {"UNKNOWN": -1, "LOW": 0, "MEDIUM": 1, "HIGH": 2, "CRITICAL": 3}
CATEGORY_DIMENSION = {
    "LOGIC_CHANGE": "change",
    "API_CHANGE": "change",
    "CONFIG_CHANGE": "change",
    "DATA_CHANGE": "change",
    "DEPENDENCY_IMPACT": "dependency",
    "SECURITY_CHANGE": "security",
    "TEST_GAP": "test",
    "UNKNOWN": None,
}


def unique(values: Iterable):
    return list(dict.fromkeys(values))


def normalize(ctx):
    findings = []
    for candidate in ctx.candidates:
        try:
            item = AgentRiskFinding.model_validate(candidate)
        except ValidationError:
            continue
        paths = [public_path(path) for path in item.affected_files]
        evidence = [ctx.evidence.get(ref) for ref in item.evidence_refs]
        if (
            any(ref is None for ref in evidence)
            or unsupported_narrative(item)
            or not set(paths).issubset(
                {ref.file_path for ref in evidence if ref and ref.file_path}
            )
            or not set(item.affected_symbols).issubset(
                {ref.symbol_name for ref in evidence if ref and ref.symbol_name}
            )
        ):
            continue
        meaning = re.sub(r"\s+", " ", f"{item.title} {item.description}".casefold())
        findings.append(
            SeedFinding(
                title=item.title,
                description=item.description,
                category=item.category,
                semantic_key="agent:" + digest(meaning)[:24],
                evidence_refs=unique(item.evidence_refs),
                affected_files=unique(paths),
                affected_symbols=unique(item.affected_symbols),
                original_ids=[item.finding_id],
                source_agents=["risk_assessment"],
                limitations=item.limitations,
                candidate=True,
                original_severity=item.severity,
                narrative=item.narrative,
            )
        )
    return findings


def fingerprint(project_id, finding):
    return digest(
        [
            project_id,
            finding.category,
            sorted(finding.affected_files),
            sorted(finding.affected_symbols),
            finding.semantic_key,
        ]
    )


def deduplicate(project_id, findings):
    fields = (
        "evidence_refs",
        "source_agents",
        "original_ids",
        "rule_ids",
        "limitations",
    )
    groups = {}
    for item in findings:
        key = fingerprint(project_id, item)
        prior, _count = groups.get(key, (None, 0))
        if prior is None:
            groups[key] = item, 1
        else:
            update = {
                field: unique([*getattr(prior, field), *getattr(item, field)])
                for field in fields
            }
            groups[key] = prior.model_copy(update=update), _count + 1
    return groups


def clamp(value):
    return round(min(100, max(0, value)), 2)


def severity(value):
    if value is None:
        return "UNKNOWN"
    if value >= 70:
        return "CRITICAL"
    if value >= 40:
        return "HIGH"
    if value >= 20:
        return "MEDIUM"
    return "LOW"


def confidence(evidence, dimensions, *, partial=False, required=None):
    sources = {item.source_type for item in evidence}
    required = required or {"GIT_DIFF", "AST", "DEPENDENCY"}
    valid = len(evidence)
    known = sum(value is not None for value in dimensions.values()) / max(
        1, len(dimensions)
    )
    source_coverage = len(sources & required) / len(required)
    score = clamp(
        35 * known
        + 25 * source_coverage
        + 25 * min(valid / 4, 1)
        + 15 * min(len(sources) / 3, 1)
        - (12 if partial else 0)
    )
    return RiskConfidence(
        score=score,
        level="HIGH" if score >= 78 else "MEDIUM" if score >= 48 else "LOW",
        evidence_count=valid,
        verified_evidence_count=valid,
        source_diversity=len(sources),
        completeness=round(known, 3),
        limitations=["输入或必需证据覆盖不完整。"] if partial or known < 1 else [],
    )


def score_dimensions(ctx, rules, options):
    security = next(item for item in rules if item.rule_id == "SEC-001")
    evidence_types = {item.source_type for item in ctx.evidence.values()}
    files = ctx.git.get("total_files", 0)
    lines = ctx.git.get("total_additions", 0) + ctx.git.get("total_deletions", 0)
    modules = ctx.git.get("modules", 0)
    change = (
        clamp(
            30 * min(files / options.change_files, 1.5)
            + 30 * min(lines / options.change_lines, 1.5)
            + 25 * min(modules / options.change_modules, 1.2)
        )
        if ctx.git_complete
        else None
    )
    dep = None
    if ctx.dep_complete and ctx.dependency:
        dep = clamp(
            15 * ctx.dependency["direct"]
            + 7 * ctx.dependency["transitive"]
            + 15 * max(0, ctx.dependency["cycle_delta"])
        )
    sensitivity = None
    if security.status == "COMPLETED":
        sensitivity = 45 if security.matched else 0
    return {
        "change": change,
        "dependency": dep,
        "security": sensitivity,
        "test": None,
        "evidence": max(
            0, 100 - 25 * len({"GIT_DIFF", "AST", "DEPENDENCY"} - evidence_types)
        )
        if ctx.evidence
        else None,
    }


def score(dimensions, weights, version, quality, *, finding=None):
    active = {
        name: weight
        for name, weight in weights.items()
        if dimensions.get(name) is not None and weight > 0
    }
    denominator = sum(active.values())
    calculations = [
        {
            "dimension": name,
            "score": value,
            "weight": weights[name],
            "effective_weight": round(100 * active.get(name, 0) / denominator, 6)
            if denominator
            else 0,
            "contribution": round(value * active.get(name, 0) / denominator, 4)
            if value is not None and denominator
            else None,
        }
        for name, value in dimensions.items()
    ]
    adjustments = []
    main = CATEGORY_DIMENSION[finding.category] if finding else "change"
    missing = [name for name, value in dimensions.items() if value is None]
    result = None
    if main and dimensions.get(main) is not None and denominator:
        result = clamp(
            sum(dimensions[name] * weight for name, weight in active.items())
            / denominator
        )
    else:
        adjustments.append("关键评分维度缺失，无法形成等级。")
    level = severity(result)
    if finding and finding.candidate and not finding.rule_ids:
        level, result = "UNKNOWN", None
        adjustments.append("Agent 候选需要确定性规则或人工验证。")
    if level == "CRITICAL" and (
        quality.level != "HIGH" or quality.source_diversity < 2 or "security" in missing
    ):
        level = "HIGH"
        adjustments.append("证据独立性或安全维度不足，未达到 CRITICAL 策略。")
    if (
        finding
        and "SEC-001" in finding.rule_ids
        and level not in {"UNKNOWN", "HIGH", "CRITICAL"}
    ):
        level = "MEDIUM"
        adjustments.append("Git 与 AST 共同指向安全敏感变更，至少安排中级人工复核。")
    if finding and finding.original_severity and finding.original_severity != level:
        adjustments.append("模型候选等级与最终策略等级分别保留。")
    return RiskScore(
        score=result,
        severity=level,
        dimensions=dimensions,
        scoring_version=version,
        calculation=calculations,
        missing_dimensions=missing,
        policy_version=POLICY_VERSION,
        adjustments=adjustments,
    )


def impact_paths(ctx, item):
    files, symbols = set(item.affected_files), set(item.affected_symbols)
    return [
        row
        for row in ctx.impacts
        if row["path"] in files
        or row["symbol"] in symbols
        or any(name in symbols for name in row["path_names"])
        or row["ref"] in item.evidence_refs
    ]


def explain(item, scoring, quality, paths):
    notes = [
        item.description,
        f"证据引用 {len(item.evidence_refs)} 项，可信度 {quality.level}。",
        f"最终等级 {scoring.severity}。确定性规则 {', '.join(item.rule_ids) or '无'}。",
    ]
    if item.affected_files:
        notes.append("影响文件 " + "、".join(item.affected_files[:6]))
    if item.affected_symbols:
        notes.append("变更符号 " + "、".join(item.affected_symbols[:6]))
    if paths:
        notes.append(
            "静态关联模块 " + "、".join(unique(row["module"] for row in paths)[:6])
        )
    if scoring.missing_dimensions:
        notes.append("未核实维度 " + "、".join(scoring.missing_dimensions))
    return [*notes, *scoring.adjustments, *item.limitations]


ACTIONS = {
    "SECURITY_CHANGE": (
        "SECURITY_REVIEW",
        "检查安全相关边界及异常处理，确认预期限制。",
    ),
    "API_CHANGE": (
        "VERIFY_CONTRACT",
        "对照旧签名和当前协议，为现有调用方验证兼容行为。",
    ),
    "DEPENDENCY_IMPACT": ("CHECK_REGRESSION", "沿已记录的直接和传递关系核查运行契约。"),
    "TEST_GAP": ("CONFIRM_COVERAGE", "人工核对候选测试和实际覆盖范围。"),
    "DATA_CHANGE": (
        "VERIFY_CONTRACT",
        "对照旧数据和新字段契约，在隔离样本中验证兼容和回滚。",
    ),
}


def recommend(item, scoring, ident):
    action, description = ACTIONS.get(
        item.category, ("REVIEW_CHANGE", "复核历史差异和最新契约，补充相应验证。")
    )
    return RiskRecommendation(
        recommendation_id="rec_" + digest([ident, action])[:20],
        finding_id=ident,
        priority="immediate"
        if scoring.severity in {"HIGH", "CRITICAL"}
        else ("verification" if item.candidate else "recommended"),
        action_type=action,
        description=description,
        affected_files=item.affected_files,
        related_evidence=item.evidence_refs,
        verification_steps=[
            "从证据 ID 查看固定版本与变更来源。",
            description,
            "在隔离测试环境记录验证结果和剩余不确定性。",
        ],
        limitations=["此建议尚待验证。"],
    )


def build_graph(ctx, findings, recommendations, limit):
    graph = nx.DiGraph()
    truncated = False

    def node(kind, key, label, **meta):
        nonlocal truncated
        ident = f"{kind}:{key}"
        if ident not in graph:
            if len(graph) >= limit:
                truncated = True
                return None
            graph.add_node(ident, type=kind, label=label, **meta)
        return ident

    def connect(left, right, kind):
        if left and right:
            graph.add_edge(left, right, type=kind)

    project = node("project", ctx.project_id, ctx.project_name)
    commit = node("commit", ctx.commit_sha, ctx.commit_sha[:12])
    connect(project, commit, "snapshot")
    for item in findings:
        root = node(
            "finding", item.finding_id, item.title, severity=item.score.severity
        )
        connect(commit, root, "assessment")
        for origin in item.source_agents:
            connect(root, node("agent", origin, origin), "source_agent")
        for reference in item.evidence_refs:
            proof = ctx.evidence[reference]
            evidence = node(
                "evidence",
                reference,
                proof.content_summary,
                source_type=proof.source_type,
            )
            connect(root, evidence, "supported_by")
            target = evidence
            if proof.file_path:
                path = node("file", digest(proof.file_path)[:18], proof.file_path)
                connect(evidence, path, "file")
                target = path
            if proof.symbol_name:
                symbol = node(
                    "symbol",
                    digest([proof.file_path, proof.symbol_name])[:18],
                    proof.symbol_name,
                )
                connect(target, symbol, "symbol")
                target = symbol
            if proof.metadata.get("module"):
                label = proof.metadata["module"]
                module = node("module", digest(label)[:18], label)
                connect(target, module, "module")
                if proof.metadata.get("path_names"):
                    names = proof.metadata["path_names"]
                    path = node("dependency_path", reference, " → ".join(names))
                    connect(module, path, "dependency_path")
            if proof.source_type == "TEST":
                connect(
                    evidence,
                    node("test", reference, proof.file_path or proof.source_id),
                    "candidate_test",
                )
        for row in impact_paths(ctx, item)[:4]:
            module = node("module", digest(row["module"])[:18], row["module"])
            connect(root, module, "impact")
            if row["path_names"]:
                connect(
                    module,
                    node("dependency_path", row["ref"], " → ".join(row["path_names"])),
                    "dependency_path",
                )
    for rec in recommendations:
        target = f"finding:{rec.finding_id}"
        if target in graph:
            connect(
                target,
                node("recommendation", rec.recommendation_id, rec.description),
                "recommendation",
            )
    for ident, data in tuple(graph.nodes(data=True)):
        if data["type"] != "evidence":
            continue
        linked = sorted(graph.predecessors(ident))[:8]
        for left, right in zip(linked, linked[1:], strict=False):
            connect(left, right, "shared_evidence")
    return EvidenceGraph(
        nodes=[{"id": key, **data} for key, data in graph.nodes(data=True)],
        edges=[
            {"source": a, "target": b, **attrs}
            for a, b, attrs in graph.edges(data=True)
        ],
        truncated=truncated,
    )


class RiskEngine:
    def __init__(self, registry, settings):
        self.registry = registry
        self.settings = settings
        self.weights = settings.agentguard_risk_weights.model_dump()
        self.version = settings.agentguard_risk_scoring_version

    def evaluate(self, ctx):
        rules, matched = self.registry.evaluate(ctx)
        dimensions = score_dimensions(ctx, rules, self.registry.options)
        quality = confidence(
            list(ctx.evidence.values()),
            dimensions,
            partial=ctx.run_status == "PARTIAL"
            or not ctx.ast_complete
            or not ctx.dep_complete,
        )
        final = score(dimensions, self.weights, self.version, quality)
        findings, recommendations = [], []
        grouped = deduplicate(ctx.project_id, [*matched, *normalize(ctx)])
        limit = self.settings.agentguard_risk_max_findings
        for key, (item, count) in list(grouped.items())[:limit]:
            ident = "risk_" + key[:24]
            evidence = [ctx.evidence[ref] for ref in item.evidence_refs]
            own = {
                **dimensions,
                "evidence": clamp(
                    30
                    + 20 * len({ref.source_type for ref in evidence})
                    + 5 * len(evidence)
                ),
            }
            category = CATEGORY_DIMENSION[item.category]
            if item.rule_ids and category and own.get(category) is not None:
                own[category] = max(own[category], 42)
            certainty = confidence(
                evidence, own, partial=ctx.run_status == "PARTIAL" or item.candidate
            )
            result = score(own, self.weights, self.version, certainty, finding=item)
            findings.append(
                RiskFinding(
                    **item.model_dump(),
                    finding_id=ident,
                    fingerprint=key,
                    merge_reason=f"{count} 条同范围同语义记录已合并。"
                    if count > 1
                    else None,
                    score=result,
                    confidence=certainty,
                    explanation=explain(
                        item, result, certainty, impact_paths(ctx, item)
                    ),
                )
            )
            recommendations.append(recommend(item, result, ident))
        findings.sort(
            key=lambda item: (-SEVERITY_ORDER[item.score.severity], item.finding_id)
        )
        recommendations.sort(
            key=lambda row: (
                {"immediate": 0, "recommended": 1, "verification": 2}[row.priority],
                row.recommendation_id,
            )
        )
        files = []
        for row in ctx.files:
            related = [item for item in findings if row["path"] in item.affected_files]
            level = max(
                (item.score.severity for item in related),
                key=SEVERITY_ORDER.get,
                default="UNKNOWN",
            )
            files.append({**row, "count": len(related), "severity": level})
        files.sort(
            key=lambda row: (
                -SEVERITY_ORDER[row["severity"]],
                -row["count"],
                row["path"],
            )
        )
        limitations = [
            *ctx.limitations,
            *final.adjustments,
            "测试覆盖维度未知，需要确认测试映射或覆盖数据。",
            *[
                f"{row.rule_id} · {row.reason}"
                for row in rules
                if row.status in {"UNAVAILABLE", "FAILED"}
            ],
        ]
        if len(grouped) > limit:
            limitations.append(f"风险列表按配置最多保留 {limit} 条。")
        severity_counts = Counter(item.score.severity for item in findings)
        categories = Counter(item.category for item in findings)
        ids = {ref for item in findings for ref in item.evidence_refs}
        evidence = sorted(
            ctx.evidence.values(),
            key=lambda item: (item.evidence_id not in ids, item.evidence_id),
        )
        return AssessmentResult(
            scoring=final,
            confidence=quality,
            findings=findings,
            evidence=evidence,
            rules=rules,
            recommendations=recommendations,
            graph=build_graph(
                ctx,
                findings,
                recommendations,
                self.settings.agentguard_risk_graph_max_nodes,
            ),
            change_summary={
                **ctx.git,
                "key_symbols": unique(row["symbol"] for row in ctx.symbols)[:30],
            },
            affected_modules=ctx.impacts,
            affected_files=files,
            test_impact=ctx.test
            or {"status": "UNKNOWN", "candidate_files": [], "confirmed_files": []},
            stats={
                "total": len(findings),
                "severity": {key: severity_counts[key] for key in SEVERITY_ORDER},
                "categories": dict(categories),
            },
            limitations=unique(item for item in limitations if item)[:60],
        )
