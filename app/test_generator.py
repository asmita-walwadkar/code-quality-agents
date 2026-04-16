import ast
from typing import List, Optional

from app.analyzer import analyze_python_code
from app.schemas import GeneratedTestCase


ISSUE_TEST_HINTS = {
    "RCA-001": "Validate error path raises or logs a specific exception instead of swallowing everything.",
    "RCA-002": "Validate expected exceptions are handled and unexpected exceptions are re-raised.",
    "RCA-003": "Validate syntax quality in CI by compiling file before runtime tests.",
    "RCA-004": "Validate function does not leak state across repeated calls.",
    "RCA-005": "Validate untrusted input is parsed safely and does not execute arbitrary code.",
    "RCA-006": "Validate subprocess invocation does not use shell=True and handles argument list safely.",
    "RCA-007": "Validate division path protects denominator and raises meaningful error on zero.",
    "RCA-008": "Validate outbound HTTP request always includes timeout parameter.",
}


def _discover_function_names(code: str) -> List[str]:
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return []

    return [node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)]


def _guess_test_file(function_names: List[str]) -> str:
    if function_names:
        return f"test_{function_names[0]}.py"
    return "test_generated_rca.py"


def _build_issue_tests(issue_ids: List[str], include_negative_tests: bool) -> List[GeneratedTestCase]:
    tests: List[GeneratedTestCase] = []
    for issue_id in issue_ids:
        tests.append(
            GeneratedTestCase(
                test_name=f"test_{issue_id.lower()}_guardrail",
                purpose=ISSUE_TEST_HINTS.get(issue_id, "Validate issue-specific behavior."),
                mapped_issue_id=issue_id,
            )
        )
        if include_negative_tests:
            tests.append(
                GeneratedTestCase(
                    test_name=f"test_{issue_id.lower()}_negative_path",
                    purpose="Validate failure/edge path stays safe and predictable.",
                    mapped_issue_id=issue_id,
                )
            )
    return tests


def _render_pytest_code(function_names: List[str], issue_ids: List[str], include_negative_tests: bool) -> str:
    import_block = "import pytest\n"

    lines = [import_block, "", "# Replace `module_under_test` with your actual module name."]

    if function_names:
        names = ", ".join(function_names)
        lines.append(f"from module_under_test import {names}")
    else:
        lines.append("# from module_under_test import your_function")

    lines.append("")

    for issue_id in issue_ids:
        lines.append(f"def test_{issue_id.lower()}_guardrail():")
        lines.append(f"    \"\"\"{ISSUE_TEST_HINTS.get(issue_id, 'Validate issue-specific behavior.')}\"\"\"")
        lines.append("    # Arrange")
        lines.append("    # TODO: prepare inputs")
        lines.append("    # Act")
        lines.append("    # TODO: call function")
        lines.append("    # Assert")
        lines.append("    assert True")
        lines.append("")

        if include_negative_tests:
            lines.append(f"def test_{issue_id.lower()}_negative_path():")
            lines.append("    \"\"\"Validate defensive behavior for bad input or unsafe path.\"\"\"")
            lines.append("    # Example")
            lines.append("    with pytest.raises(Exception):")
            lines.append("        raise Exception('replace with real negative-path call')")
            lines.append("")

    if not issue_ids:
        lines.append("def test_smoke_generated():")
        lines.append("    \"\"\"Base smoke test when no RCA issue was detected.\"\"\"")
        lines.append("    assert True")

    return "\n".join(lines).strip() + "\n"


def generate_test_cases(
    code: str,
    requested_issue_id: Optional[str],
    include_negative_tests: bool,
) -> tuple[str, List[GeneratedTestCase], str]:
    issues = analyze_python_code(code)
    issue_ids = [issue.issue_id for issue in issues]

    if requested_issue_id:
        issue_ids = [issue_id for issue_id in issue_ids if issue_id == requested_issue_id]

    unique_issue_ids: List[str] = []
    for issue_id in issue_ids:
        if issue_id not in unique_issue_ids:
            unique_issue_ids.append(issue_id)

    function_names = _discover_function_names(code)
    suggested_file = _guess_test_file(function_names)
    generated_tests = _build_issue_tests(unique_issue_ids, include_negative_tests)
    pytest_code = _render_pytest_code(function_names, unique_issue_ids, include_negative_tests)

    return suggested_file, generated_tests, pytest_code
