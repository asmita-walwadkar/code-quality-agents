import ast
from typing import Dict, List

from app.analyzer import analyze_python_code
from app.schemas import ImprovementSuggestion


def _collect_metrics(code: str) -> Dict[str, int]:
    lines = code.splitlines()
    non_empty = [line for line in lines if line.strip()]

    metrics = {
        "total_lines": len(lines),
        "non_empty_lines": len(non_empty),
        "functions": 0,
        "classes": 0,
        "try_blocks": 0,
        "except_blocks": 0,
        "has_docstrings": 0,
    }

    try:
        tree = ast.parse(code)
    except SyntaxError:
        return metrics

    metrics["functions"] = sum(isinstance(node, ast.FunctionDef) for node in ast.walk(tree))
    metrics["classes"] = sum(isinstance(node, ast.ClassDef) for node in ast.walk(tree))
    metrics["try_blocks"] = sum(isinstance(node, ast.Try) for node in ast.walk(tree))
    metrics["except_blocks"] = sum(isinstance(node, ast.ExceptHandler) for node in ast.walk(tree))
    metrics["has_docstrings"] = 1 if ast.get_docstring(tree) else 0
    return metrics


def evaluate_python_code(code: str) -> dict:
    issues = analyze_python_code(code)
    metrics = _collect_metrics(code)

    high = sum(1 for issue in issues if issue.severity == "high")
    medium = sum(1 for issue in issues if issue.severity == "medium")
    low = sum(1 for issue in issues if issue.severity == "low")

    score = 100
    score -= high * 15
    score -= medium * 8
    score -= low * 3

    if metrics["non_empty_lines"] > 150:
        score -= 5
    if metrics["has_docstrings"] == 0:
        score -= 4

    score = max(0, min(100, score))

    if score >= 85:
        risk_level = "low"
    elif score >= 65:
        risk_level = "medium"
    else:
        risk_level = "high"

    strengths: List[str] = []
    weaknesses: List[str] = []
    suggestions: List[ImprovementSuggestion] = []

    if len(issues) == 0:
        strengths.append("No RCA rule violations were detected by the current analyzer ruleset.")
    else:
        weaknesses.append(f"Detected {len(issues)} potential issue(s) from RCA checks.")

    if metrics["functions"] > 0:
        strengths.append("Code has explicit function boundaries, which supports testability.")
    else:
        weaknesses.append("Code lacks explicit function decomposition; this hurts reuse and testing.")
        suggestions.append(
            ImprovementSuggestion(
                priority="high",
                title="Refactor into functions",
                rationale="Function boundaries reduce side effects and simplify unit tests.",
                suggested_action="Extract repeated or sequential blocks into named functions with clear inputs/outputs.",
            )
        )

    if metrics["has_docstrings"] == 0:
        weaknesses.append("No module-level docstring detected.")
        suggestions.append(
            ImprovementSuggestion(
                priority="medium",
                title="Add module documentation",
                rationale="Docstrings improve maintainability and onboarding speed.",
                suggested_action="Add a module docstring describing purpose, inputs, outputs, and major assumptions.",
            )
        )
    else:
        strengths.append("Module-level documentation exists.")

    issue_priority_map = {
        "RCA-005": ("high", "Replace eval/exec", "Using dynamic execution is a major security risk."),
        "RCA-006": ("high", "Harden subprocess usage", "shell=True may expose command-injection vectors."),
        "RCA-001": ("high", "Avoid bare except", "Bare exception handlers hide root causes and critical errors."),
        "RCA-004": ("high", "Fix mutable defaults", "Shared mutable defaults can leak state across calls."),
        "RCA-007": ("high", "Guard division operations", "Unchecked denominator can crash execution."),
        "RCA-008": ("medium", "Set network timeouts", "Missing timeout can stall workers and reduce availability."),
        "RCA-002": ("medium", "Narrow exception handling", "Overly broad exception catches reduce observability."),
        "RCA-003": ("high", "Fix syntax errors first", "Syntax failures block runtime and downstream analysis."),
    }

    existing_titles = set(suggestion.title for suggestion in suggestions)
    for issue in issues:
        if issue.issue_id not in issue_priority_map:
            continue
        priority, title, rationale = issue_priority_map[issue.issue_id]
        if title in existing_titles:
            continue
        suggestions.append(
            ImprovementSuggestion(
                priority=priority,
                title=title,
                rationale=rationale,
                suggested_action=issue.recommendation,
            )
        )
        existing_titles.add(title)

    if not suggestions:
        suggestions.append(
            ImprovementSuggestion(
                priority="low",
                title="Expand quality gates",
                rationale="No urgent weaknesses were found, so focus on prevention.",
                suggested_action="Add linting, type checks, and CI test coverage thresholds to sustain code quality.",
            )
        )

    summary = (
        f"Overall score {score}/100 with {risk_level} risk. "
        f"RCA found {len(issues)} issue(s): {high} high, {medium} medium, {low} low."
    )

    return {
        "overall_score": score,
        "risk_level": risk_level,
        "summary": summary,
        "metrics": metrics,
        "strengths": strengths,
        "weaknesses": weaknesses,
        "improvement_suggestions": suggestions,
    }
