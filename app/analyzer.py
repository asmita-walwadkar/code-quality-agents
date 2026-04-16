import ast
import re
from typing import List, Optional

from app.schemas import AnalysisIssue


def _find_line_number(code: str, pattern: str) -> Optional[int]:
    for idx, line in enumerate(code.splitlines(), start=1):
        if re.search(pattern, line):
            return idx
    return None


def _append_issue(
    issues: List[AnalysisIssue],
    issue_id: str,
    title: str,
    severity: str,
    category: str,
    line: Optional[int],
    root_cause: str,
    recommendation: str,
    example_fix: str,
    confidence: str,
) -> None:
    issues.append(
        AnalysisIssue(
            issue_id=issue_id,
            title=title,
            severity=severity,
            category=category,
            line=line,
            root_cause=root_cause,
            recommendation=recommendation,
            example_fix=example_fix,
            confidence=confidence,
        )
    )


def _is_mutable_literal(node: ast.AST) -> bool:
    return isinstance(node, (ast.List, ast.Dict, ast.Set))


def _is_requests_call(node: ast.Call) -> bool:
    if isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name):
        return node.func.value.id == "requests"
    return False


def analyze_python_code(code: str) -> List[AnalysisIssue]:
    issues: List[AnalysisIssue] = []

    line = _find_line_number(code, r"^\s*except\s*:\s*$")
    if line is not None:
        _append_issue(
            issues=issues,
            issue_id="RCA-001",
            title="Bare except block",
            severity="high",
            category="error-handling",
            line=line,
            root_cause="Using `except:` catches all exceptions including system-exit signals, which can hide real failures.",
            recommendation="Catch specific exceptions and log actionable context.",
            example_fix="except ValueError as exc:\n    logger.exception('Invalid input', exc_info=exc)",
            confidence="high",
        )

    line = _find_line_number(code, r"^\s*except\s+Exception(\s+as\s+\w+)?\s*:\s*$")
    if line is not None:
        _append_issue(
            issues=issues,
            issue_id="RCA-002",
            title="Overly broad exception handling",
            severity="medium",
            category="error-handling",
            line=line,
            root_cause="`except Exception` may hide programming errors and reduce debuggability.",
            recommendation="Catch only expected exceptions and re-raise unknown ones.",
            example_fix="except (ValueError, TypeError) as exc:\n    handle_known_error(exc)\nexcept Exception:\n    raise",
            confidence="medium",
        )

    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        _append_issue(
            issues=issues,
            issue_id="RCA-003",
            title="Syntax error detected",
            severity="high",
            category="syntax",
            line=exc.lineno,
            root_cause=f"Python parser failed with: {exc.msg}.",
            recommendation="Fix syntax first before runtime validation.",
            example_fix="Re-check indentation, missing colons, parentheses, and quotes around this line.",
            confidence="high",
        )
        return issues

    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            for default_node in node.args.defaults:
                if _is_mutable_literal(default_node):
                    _append_issue(
                        issues=issues,
                        issue_id="RCA-004",
                        title="Mutable default argument",
                        severity="high",
                        category="logic",
                        line=getattr(default_node, "lineno", node.lineno),
                        root_cause="Mutable defaults are created once and shared across function calls, causing state leakage.",
                        recommendation="Use `None` default and create a new object inside the function.",
                        example_fix=f"def {node.name}(items=None):\n    items = [] if items is None else items",
                        confidence="high",
                    )

        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in {"eval", "exec"}:
            _append_issue(
                issues=issues,
                issue_id="RCA-005",
                title=f"Use of {node.func.id}",
                severity="high",
                category="security",
                line=node.lineno,
                root_cause=f"`{node.func.id}` can execute untrusted input and lead to code injection.",
                recommendation="Use safe parsers (`ast.literal_eval` for literals) or explicit parsing/dispatch logic.",
                example_fix="from ast import literal_eval\nvalue = literal_eval(user_input)",
                confidence="high",
            )

        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if isinstance(node.func.value, ast.Name) and node.func.value.id == "subprocess":
                if node.func.attr in {"run", "Popen", "call", "check_output", "check_call"}:
                    for kw in node.keywords:
                        if kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                            _append_issue(
                                issues=issues,
                                issue_id="RCA-006",
                                title="subprocess called with shell=True",
                                severity="high",
                                category="security",
                                line=node.lineno,
                                root_cause="`shell=True` allows shell interpretation and may enable command injection.",
                                recommendation="Pass a list of arguments with `shell=False` and validate external inputs.",
                                example_fix="subprocess.run([\"python\", \"script.py\"], check=True, shell=False)",
                                confidence="high",
                            )

        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
            if isinstance(node.right, ast.Constant) and node.right.value == 0:
                _append_issue(
                    issues=issues,
                    issue_id="RCA-007",
                    title="Division by zero",
                    severity="high",
                    category="runtime",
                    line=node.lineno,
                    root_cause="Dividing by zero raises `ZeroDivisionError` and crashes execution.",
                    recommendation="Validate denominator before division.",
                    example_fix="if denominator == 0:\n    raise ValueError('denominator cannot be zero')",
                    confidence="high",
                )

        if isinstance(node, ast.Call) and _is_requests_call(node):
            has_timeout = any(kw.arg == "timeout" for kw in node.keywords)
            if not has_timeout:
                _append_issue(
                    issues=issues,
                    issue_id="RCA-008",
                    title="HTTP request without timeout",
                    severity="medium",
                    category="reliability",
                    line=node.lineno,
                    root_cause="Network calls without timeout can block worker threads and degrade service availability.",
                    recommendation="Provide an explicit timeout for every network request.",
                    example_fix="requests.get(url, timeout=10)",
                    confidence="high",
                )

    return issues
