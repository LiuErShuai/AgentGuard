from html import escape

from app.risk_engine.schemas import RiskAnalysisReport

FORMATS = {
    "json": ("application/json", "json"),
    "markdown": ("text/markdown", "md"),
    "html": ("text/html", "html"),
}


def sections(report):
    assessment, data = report.assessment, report.assessment.result
    yield (
        "执行摘要",
        [
            report.executive_summary,
            f"项目 {assessment.project_name} · 工作流 {assessment.workflow_run_id}",
            f"目标提交 {assessment.commit_sha} · 评分版本 {assessment.scoring_version}",
            f"规则集 {assessment.rule_set_version} · 报告版本 {report.report_version}",
            f"可信度 {data.confidence.level}（{data.confidence.score}）",
        ],
    )
    change = data.change_summary
    yield (
        "代码变更概览",
        [
            f"{change.get('total_files', '未知')} 个变更文件，"
            f"新增 {change.get('total_additions', '未知')} 行，"
            f"删除 {change.get('total_deletions', '未知')} 行。",
            f"Python 模块 {change.get('modules', '未知')} 个。",
            *change.get("key_symbols", []),
        ],
    )
    yield (
        "风险统计",
        [
            *[f"{key} · {value}" for key, value in data.stats["severity"].items()],
            *[f"{key} · {value}" for key, value in data.stats["categories"].items()],
        ],
    )
    findings = []
    for item in data.findings:
        findings.extend(
            [
                f"{item.title} · {item.finding_id} · {item.category}"
                f" · {item.score.severity}",
                f"分数 {item.score.score if item.score.score is not None else '未知'}"
                f" · 可信度 {item.confidence.level}",
                *item.explanation,
                f"证据 {', '.join(item.evidence_refs)}",
            ]
        )
        if item.narrative:
            findings.append(f"代码事实 · {item.description}")
            findings.extend(
                f"风险推断 · {entry.statement}（适用范围 {entry.scope}）"
                for entry in item.narrative.inferences
            )
            findings.extend(f"未确认 · {note}" for note in item.narrative.unknowns)
    yield "风险详细分析", findings or ["当前记录中没有通过校验的风险条目。"]
    yield (
        "影响范围分析",
        [
            f"{item['module']} · {item['impact_type']}"
            f" · {' → '.join(item['path_names'])}"
            for item in data.affected_modules
        ]
        or ["没有可列出的静态依赖影响路径。"],
    )
    yield (
        "测试影响分析",
        [
            data.test_impact["status"],
            *[f"候选测试 {value}" for value in data.test_impact["candidate_files"]],
            *[f"已确认测试 {value}" for value in data.test_impact["confirmed_files"]],
            *data.test_impact.get("limitations", []),
        ],
    )
    yield (
        "修复与验证建议",
        [
            f"{item.priority} · {item.description}"
            f"（{'、'.join(item.verification_steps)}）"
            for item in data.recommendations
        ],
    )
    yield (
        "证据与分析限制",
        [
            *data.limitations,
            *[
                f"{item.evidence_id} · {item.source_type} · {item.source_id}"
                f" · {item.file_path or ''} · {item.commit_sha}"
                for item in data.evidence
            ],
        ],
    )


def md_text(value):
    text = " ".join(str(value).splitlines())
    return (
        escape(text, quote=False)
        .replace("[", "\\[")
        .replace("]", "\\]")
        .replace("`", "\\`")
    )


def render(report: RiskAnalysisReport):
    md = ["# AgentGuard 风险评估"]
    html = [
        '<!doctype html><html lang="zh-CN"><meta charset="utf-8">',
        '<meta http-equiv="Content-Security-Policy" '
        "content=\"default-src 'none'; base-uri 'none'; form-action 'none'\">",
        "<title>AgentGuard 风险评估</title><body><main><h1>AgentGuard 风险评估</h1>",
    ]
    for title, raw_lines in sections(report):
        md.extend(["", "## " + title, ""])
        html.extend(["<section>", "<h2>" + escape(title) + "</h2>", "<ul>"])
        for line in raw_lines:
            md.append("- " + md_text(line))
            html.append("<li>" + escape(str(line), quote=True) + "</li>")
        html.extend(["</ul>", "</section>"])
    html.append("</main></body></html>")
    return {
        "json": report.model_dump_json(indent=2),
        "markdown": "\n".join(md) + "\n",
        "html": "\n".join(html) + "\n",
    }
