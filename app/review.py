import difflib
from datetime import datetime, timezone
from typing import Dict, List, Optional
from uuid import uuid4

from app.schemas import AppliedFix


_REVIEW_STORE: Dict[str, Dict] = {}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _build_risk_notes(applied_fixes: List[AppliedFix], skipped_issues: List[str]) -> List[str]:
    notes: List[str] = []

    high_risk_fix_ids = {"RCA-005", "RCA-006", "RCA-001", "RCA-004"}
    applied_ids = {item.issue_id for item in applied_fixes}

    if applied_ids.intersection(high_risk_fix_ids):
        notes.append("High-impact security/runtime fixes detected; require human verification before release.")

    if skipped_issues:
        notes.append(f"Some issues were not auto-fixed: {', '.join(skipped_issues)}.")

    if not notes:
        notes.append("No critical risks identified by automated review rules.")

    return notes


def create_fix_review(
    original_code: str,
    fixed_code: str,
    applied_fixes: List[AppliedFix],
    skipped_issues: List[str],
    reviewer: Optional[str],
) -> Dict:
    review_id = f"REV-{uuid4().hex[:10].upper()}"

    diff_lines = difflib.unified_diff(
        original_code.splitlines(),
        fixed_code.splitlines(),
        fromfile="original.py",
        tofile="fixed.py",
        lineterm="",
    )
    diff_preview = "\n".join(diff_lines)

    checklist = [
        "Validate fix behavior with representative positive test cases.",
        "Validate negative/edge paths still fail safely.",
        "Check logging/observability for changed error paths.",
        "Confirm security-sensitive changes match policy.",
    ]

    risk_notes = _build_risk_notes(applied_fixes=applied_fixes, skipped_issues=skipped_issues)

    status = "pending"
    summary = (
        f"Review created with {len(applied_fixes)} applied fix(es) and {len(skipped_issues)} skipped issue(s). "
        "Awaiting human approval decision."
    )

    review_record = {
        "review_id": review_id,
        "status": status,
        "summary": summary,
        "risk_notes": risk_notes,
        "checklist": checklist,
        "diff_preview": diff_preview,
        "requires_human_approval": True,
        "reviewer": reviewer,
        "comments": None,
        "created_at": _now_iso(),
        "decided_at": None,
    }

    _REVIEW_STORE[review_id] = review_record
    return review_record


def decide_fix_review(review_id: str, decision: str, reviewer: str, comments: Optional[str]) -> Dict:
    if review_id not in _REVIEW_STORE:
        raise KeyError(f"Review id {review_id} not found")

    record = _REVIEW_STORE[review_id]
    if record["status"] != "pending":
        raise ValueError(f"Review id {review_id} already decided with status {record['status']}")

    if decision not in {"approve", "reject"}:
        raise ValueError("Decision must be 'approve' or 'reject'")

    record["status"] = "approved" if decision == "approve" else "rejected"
    record["reviewer"] = reviewer
    record["comments"] = comments
    record["decided_at"] = _now_iso()

    return {
        "review_id": review_id,
        "status": record["status"],
        "reviewer": reviewer,
        "comments": comments,
        "decided_at": record["decided_at"],
    }
