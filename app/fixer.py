import re
from typing import List, Optional, Tuple

from app.analyzer import analyze_python_code
from app.schemas import AppliedFix


def _ensure_literal_eval_import(code: str) -> str:
    if "literal_eval" in code:
        return code

    lines = code.splitlines()
    insert_idx = 0
    for idx, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("import ") or stripped.startswith("from "):
            insert_idx = idx + 1
            continue
        if stripped == "":
            continue
        break
    lines.insert(insert_idx, "from ast import literal_eval")
    return "\n".join(lines)


def _apply_single_fix(code: str, issue_id: str) -> Tuple[str, bool]:
    updated = code

    if issue_id == "RCA-001":
        updated, count = re.subn(
            r"(?m)^(\s*)except\s*:\s*$",
            r"\1except Exception as exc:",
            updated,
        )
        return updated, count > 0

    if issue_id == "RCA-002":
        updated, count = re.subn(
            r"(?m)^(\s*)except\s+Exception\s*:\s*$",
            r"\1except Exception as exc:",
            updated,
        )
        return updated, count > 0

    if issue_id == "RCA-004":
        pattern = r"(?m)^(?P<head>\s*def\s+\w+\(.*?)(?P<var>\w+)\s*=\s*(?P<mutable>\[\]|\{\}|set\(\))(?P<tail>.*\)\s*:)\s*$"

        def repl(match: re.Match) -> str:
            return f"{match.group('head')}{match.group('var')}=None{match.group('tail')}"

        updated, count = re.subn(pattern, repl, updated)
        return updated, count > 0

    if issue_id == "RCA-005":
        replaced = False
        for bad in ("eval(", "exec("):
            if bad in updated:
                updated = updated.replace(bad, "literal_eval(")
                replaced = True
        if replaced:
            updated = _ensure_literal_eval_import(updated)
        return updated, replaced

    if issue_id == "RCA-006":
        updated, count = re.subn(r"shell\s*=\s*True", "shell=False", updated)
        return updated, count > 0

    if issue_id == "RCA-008":
        updated, count = re.subn(
            r"requests\.(get|post|put|delete|patch|head|options)\(([^)\n]*?)\)",
            lambda m: (
                m.group(0)
                if "timeout=" in m.group(2)
                else f"requests.{m.group(1)}({m.group(2)}, timeout=10)"
            ),
            updated,
        )
        return updated, count > 0

    return updated, False


def fix_python_code(code: str, requested_issue_id: Optional[str]) -> Tuple[str, List[AppliedFix], List[str]]:
    issues = analyze_python_code(code)
    if requested_issue_id:
        issues = [issue for issue in issues if issue.issue_id == requested_issue_id]

    fixable_rules = {"RCA-001", "RCA-002", "RCA-004", "RCA-005", "RCA-006", "RCA-008"}
    updated = code
    applied: List[AppliedFix] = []
    skipped: List[str] = []

    seen_issue_ids: List[str] = []
    for issue in issues:
        if issue.issue_id in seen_issue_ids:
            continue
        seen_issue_ids.append(issue.issue_id)

    for issue_id in seen_issue_ids:
        if issue_id not in fixable_rules:
            skipped.append(issue_id)
            continue

        new_code, changed = _apply_single_fix(updated, issue_id)
        if changed:
            applied.append(
                AppliedFix(
                    issue_id=issue_id,
                    description=f"Applied automatic patch for {issue_id}.",
                    reason="Pattern-based fix matched and was updated in source code.",
                )
            )
            updated = new_code
        else:
            skipped.append(issue_id)

    return updated, applied, skipped
