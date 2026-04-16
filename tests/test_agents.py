from app.analyzer import analyze_python_code
from app.deployment import build_deployment_plan
from app.evaluator import evaluate_python_code
from app.fixer import fix_python_code
from app.log_analyzer import analyze_logs_for_unauthorized_access
from app.review import create_fix_review, decide_fix_review
from app.test_generator import generate_test_cases


def test_analyzer_flags_eval_and_bare_except():
    code = """
def run(cmd):
    try:
        return eval(cmd)
    except:
        return None
"""
    issues = analyze_python_code(code)
    ids = {issue.issue_id for issue in issues}
    assert "RCA-001" in ids
    assert "RCA-005" in ids


def test_fixer_replaces_eval_and_adds_import():
    code = """
def run(cmd):
    return eval(cmd)
"""
    fixed_code, applied, skipped = fix_python_code(code, "RCA-005")
    assert "literal_eval(" in fixed_code
    assert "from ast import literal_eval" in fixed_code
    assert any(item.issue_id == "RCA-005" for item in applied)
    assert skipped == []


def test_review_agent_pending_to_approved_flow():
    review = create_fix_review(
        original_code="def f():\n    return 1\n",
        fixed_code="def f():\n    return 2\n",
        applied_fixes=[],
        skipped_issues=[],
        reviewer="asmita",
    )
    assert review["status"] == "pending"
    assert review["requires_human_approval"] is True

    decision = decide_fix_review(
        review_id=review["review_id"],
        decision="approve",
        reviewer="asmita",
        comments="Looks correct",
    )
    assert decision["status"] == "approved"
    assert decision["reviewer"] == "asmita"


def test_test_generator_returns_pytest_template():
    code = """
def divide(a, b):
    return a / 0
"""
    suggested_file, generated_tests, pytest_code = generate_test_cases(
        code=code,
        requested_issue_id=None,
        include_negative_tests=True,
    )

    assert suggested_file.startswith("test_")
    assert len(generated_tests) >= 1
    assert "import pytest" in pytest_code
    assert "test_rca_007_guardrail" in pytest_code


def test_evaluator_generates_report_with_suggestions():
    code = """
def run(cmd):
    return eval(cmd)
"""
    report = evaluate_python_code(code)
    assert "overall_score" in report
    assert "risk_level" in report
    assert isinstance(report.get("improvement_suggestions"), list)
    assert any(item.title == "Replace eval/exec" for item in report["improvement_suggestions"])


def test_deployment_plan_for_kubernetes_contains_rollout_step():
    artifacts, steps, security_checks, rollback_plan, summary = build_deployment_plan(
        environment="staging",
        platform="kubernetes",
        service_name="code-analyzer",
        port=8000,
        replicas=2,
        include_ci=True,
    )
    assert any("deployment.yaml" in item for item in artifacts)
    assert any(step.title == "Verify rollout" for step in steps)
    assert len(security_checks) > 0
    assert len(rollback_plan) > 0
    assert "kubernetes" in summary


def test_log_analyzer_detects_unauthorized_access_and_repeated_ip():
    logs = """
2026-03-29T10:11:01Z level=warn msg='Failed login' user=alice ip=10.1.1.5 status=401
2026-03-29T10:11:03Z level=warn msg='Unauthorized access denied' user=alice ip=10.1.1.5 status=403
2026-03-29T10:11:05Z level=warn msg='Invalid token' user=alice ip=10.1.1.5 status=401
"""
    report = analyze_logs_for_unauthorized_access(logs, threshold=2)
    assert report["suspicious_events"] >= 3
    assert report["high_severity_events"] >= 1
    assert any((finding.ip_address == "10.1.1.5") for finding in report["findings"])
