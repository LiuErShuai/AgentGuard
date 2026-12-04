import ast
import re
from fractions import Fraction

from app.git.diff_parser import parse_hunks

UNSUPPORTED_SCOPE = re.compile(
    r"\b(?:all|every|any|each)\s+(?:possible\s+)?"
    r"(?:inputs?|callers?|requests?|environments?|cases|users?|outputs?|modules?)\b"
    r"|\b(?:always|never|guaranteed|full runtime call chain|entire call chain)\b"
    r"|(?:(?:production|live)\s+(?:api|endpoint|service|environment)"
    r"(?:\s+\w+){0,3}\s+(?:changed|failed|broke|is affected))"
    r"|(?:所有|全部|每个|每种|任意|任何)(?:可能的)?(?:输入|调用方|请求|环境|用户|结果|模块)"
    r"|(?:必然|一定会|完整(?:运行时)?调用链|实际执行结果|生产(?:接口|服务|环境)已)",
    re.I,
)
UNCERTAINTY = re.compile(
    r"\b(?:may|might|could|potential(?:ly)?|possibly|should verify|"
    r"should be (?:verified|checked)|needs? verification)\b"
    r"|可能|有待|或需|需验证|尚需|建议[^。；\n]{0,100}(?:验证|核查|检查)",
    re.I,
)
NUMERIC_ASSERTION = re.compile(
    r"(?:\d|[\w)])\s*(?:=|→|->)\s*-?\d|(?:returns?|结果(?:为|是)|变为)\s*-?\d",
    re.I,
)
LIMITED_CLAIM = re.compile(
    r"(?:\b(?:not|cannot|no evidence|unknown whether)\b"
    r"|并非|不意味着|不能证明|无法确认|不能断言)",
    re.I,
)
LABELS = {
    "FILE_CHANGED": "文件变更",
    "RETURN_CHANGED": "返回表达式变更",
    "IMPORT_ADDED": "新增导入",
    "CALL_ADDED": "新增调用点",
}


def scope_violation(text):
    for match in UNSUPPORTED_SCOPE.finditer(text):
        prefix = re.split(
            r"[，。；,;.!?\n]", text[max(0, match.start() - 48) : match.start()]
        )[-1]
        if not LIMITED_CLAIM.search(prefix):
            return True
    return False


def unsupported_narrative(row):
    texts = (row.title, row.description, row.basis, *row.recommendations)
    return any(scope_violation(text) for text in texts)


def expression(text):
    if not text:
        return None
    try:
        return ast.parse(text.strip(), mode="eval").body
    except (SyntaxError, ValueError, RecursionError):
        return None


def statements(text):
    if not text:
        return []
    try:
        return ast.parse(text.strip()).body
    except (SyntaxError, ValueError, RecursionError):
        return []


def arithmetic(node, value):
    if isinstance(node, ast.Name):
        return value
    if isinstance(node, ast.Constant) and type(node.value) in {int, float}:
        if abs(node.value) <= 1_000_000:
            return Fraction(str(node.value))
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        result = arithmetic(node.operand, value)
        return -result if isinstance(node.op, ast.USub) else result
    if isinstance(node, ast.BinOp):
        left, right = arithmetic(node.left, value), arithmetic(node.right, value)
        if isinstance(node.op, ast.Add):
            return left + right
        if isinstance(node.op, ast.Sub):
            return left - right
        if isinstance(node.op, ast.Mult):
            return left * right
    raise ValueError("unsupported arithmetic")


def arithmetic_example(before, after, sample):
    nodes = [node for expr in (before, after) for node in ast.walk(expr)]
    names = {node.id for node in nodes if isinstance(node, ast.Name)}
    if len(names) != 1 or len(nodes) > 30:
        return None
    number = Fraction(str(sample))
    try:
        old, new = (arithmetic(expr, number) for expr in (before, after))
    except (ValueError, OverflowError):
        return None
    return f" 静态代数算例 {next(iter(names))}={number}，旧值 {old}，新值 {new}。"


def returns(lines):
    return {
        ast.unparse(stmt.value)
        for line in lines
        for stmt in statements(line)
        if isinstance(stmt, ast.Return) and stmt.value is not None
    }


def fact_description(fact, source):
    path = source.get("file_path")
    diff = source.get("diff_reference")
    if (
        not path
        or not source.get("commit_sha")
        or not diff
        or source.get("source_type") != "GIT_DIFF"
        or not diff.get("locations")
    ):
        return None
    hunks = parse_hunks(diff["excerpt"], max_lines=80)
    if fact.kind == "FILE_CHANGED":
        if hunks and not any((fact.before, fact.after, fact.sample_input is not None)):
            return f"{path} 有可定位的代码差异。"
        return None

    if fact.kind == "RETURN_CHANGED":
        before, after = expression(fact.before), expression(fact.after)
        if before is None or after is None:
            return None
        old, new = ast.unparse(before), ast.unparse(after)
        if old == new or not any(
            old
            in returns(line.content for line in hunk.lines if line.type == "deletion")
            and new
            in returns(line.content for line in hunk.lines if line.type == "addition")
            for hunk in hunks
        ):
            return None
        text = f"{path} 的同一差异块移除了返回表达式「{old}」，并添加了「{new}」。"
        if fact.sample_input is not None:
            sample = arithmetic_example(before, after, fact.sample_input)
            if sample is None:
                return None
            text += sample
        return text

    if fact.before is not None or fact.sample_input is not None:
        return None
    added = [
        stmt
        for hunk in hunks
        for line in hunk.lines
        if line.type == "addition"
        for stmt in statements(line.content)
    ]
    if fact.kind == "IMPORT_ADDED":
        proposed = statements(fact.after)
        if len(proposed) == 1 and isinstance(proposed[0], (ast.Import, ast.ImportFrom)):
            code = ast.unparse(proposed[0])
            if any(ast.unparse(stmt) == code for stmt in added):
                return f"{path} 新增导入「{code}」。"
    if fact.kind == "CALL_ADDED":
        call = expression(fact.after)
        if isinstance(call, ast.Call):
            code = ast.unparse(call)
            if any(
                isinstance(node, ast.Call) and ast.unparse(node) == code
                for stmt in added
                for node in ast.walk(stmt)
            ):
                return f"{path} 新增调用表达式「{code}」。此处仅核实静态调用点。"
    return None


def validate_narrative(row, evidence):
    if unsupported_narrative(row):
        return None, "风险描述扩大了输入、影响范围或运行时结论"
    if row.narrative is None:
        return {}, None
    facts, fact_paths = [], set()
    for fact in row.narrative.facts:
        if (
            fact.evidence_ref not in row.evidence_refs
            or fact.evidence_ref not in evidence
        ):
            return None, "直接事实缺少同条风险中已核验的证据"
        source = evidence[fact.evidence_ref]
        detail = fact_description(fact, source)
        if detail is None:
            return None, "直接事实的表达式、调用、导入或算例无法从所引差异复核"
        facts.append(detail)
        fact_paths.add(source["file_path"])
    refs = {fact.evidence_ref for fact in row.narrative.facts}
    related_paths = {
        evidence[ref]["file_path"]
        for ref in row.evidence_refs
        if ref in evidence and evidence[ref]["source_type"] == "DEPENDENCY"
    }
    if not set(row.affected_files) <= fact_paths | related_paths:
        return None, "受影响模块缺少直接变更或依赖证据"
    for item in row.narrative.inferences:
        text = f"{item.statement} {item.scope}"
        claimed_refs = set(item.evidence_refs)
        if (
            not claimed_refs <= set(row.evidence_refs)
            or not claimed_refs.intersection(refs)
            or not UNCERTAINTY.search(item.statement)
            or scope_violation(text)
            or NUMERIC_ASSERTION.search(text)
        ):
            return None, "推断缺少可核验依据、明确范围或不确定性标记"
    if any(scope_violation(note) for note in row.narrative.unknowns):
        return None, "未知项包含超出证据范围的确定性表述"
    first = row.narrative.facts[0]
    title = f"{evidence[first.evidence_ref]['file_path']} · {LABELS[first.kind]}"
    return {
        "title": title[:400],
        "description": " ".join(dict.fromkeys(facts))[:400],
        "basis": "已核对当前比较的 Git 差异。推断与未知项独立列出。",
    }, None
