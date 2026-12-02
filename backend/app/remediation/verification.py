import ast


def contracts(content):
    root = ast.parse(content)
    signatures = {}
    scopes = [("", root.body)]
    scopes.extend(
        (node.name + ".", node.body)
        for node in root.body
        if isinstance(node, ast.ClassDef) and not node.name.startswith("_")
    )
    for prefix, body in scopes:
        for node in body:
            if isinstance(
                node, (ast.FunctionDef, ast.AsyncFunctionDef)
            ) and not node.name.startswith("_"):
                returns = " -> " + ast.unparse(node.returns) if node.returns else ""
                callee = prefix + node.name
                modifier = "async " if isinstance(node, ast.AsyncFunctionDef) else ""
                signatures[callee] = (
                    modifier + callee + "(" + ast.unparse(node.args) + ")" + returns
                )
    imports = sorted(
        {
            ast.unparse(node)
            for node in ast.walk(root)
            if isinstance(node, (ast.Import, ast.ImportFrom))
        }
    )
    return signatures, imports


def compare(before, after):
    comparison = {}
    for file, content in after.items():
        old_signatures, old_imports = contracts(before[file])
        signatures, imports = contracts(content)
        comparison[file] = {
            "changed_public_signatures": sorted(
                name
                for name in old_signatures
                if old_signatures[name] != signatures.get(name)
            ),
            "added_imports": sorted(set(imports) - set(old_imports)),
            "removed_imports": sorted(set(old_imports) - set(imports)),
        }
    return comparison


def report(row, patch, execution, comparison, risk):
    status = "FAILED" if risk and risk["new_critical_findings"] else execution["status"]
    if status == "PASSED" or (comparison and status == "NOT_RUN"):
        status = "PARTIALLY_VERIFIED"
    observed = (
        {finding["fingerprint"]: finding for finding in risk["after"]["findings"]}
        if risk
        else {}
    )
    return {
        "session_id": row.id,
        "commit_sha": row.commit_sha,
        "source_report_id": row.report_id,
        "patch_digest": patch.digest,
        "execution": execution,
        "status": status,
        "findings": [
            {
                "finding_id": finding["finding_id"],
                "before": finding["score"]["severity"],
                "after": observed[finding["fingerprint"]]["score"]["severity"]
                if finding["fingerprint"] in observed
                else "UNKNOWN",
                "resolution": "STILL_PRESENT"
                if finding["fingerprint"] in observed
                else "UNKNOWN",
            }
            for finding in row.source["findings"]
        ],
        "static_comparison": comparison,
        "risk_comparison": risk,
        "limitations": [
            *(
                ["本地流程仅进行静态验证。项目测试未运行，运行时行为仍待验证。"]
                if execution["status"] == "NOT_RUN"
                else []
            ),
            "复评仅覆盖同时存在于历史基线与补丁范围内的 Python 文件。"
            "项目范围的风险及测试覆盖仍需验证。",
        ],
    }
