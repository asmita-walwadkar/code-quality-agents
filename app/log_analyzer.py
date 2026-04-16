import re
from collections import defaultdict
from typing import Dict, List, Optional

from app.schemas import UnauthorizedAccessFinding


IP_PATTERN = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
USER_PATTERN = re.compile(r"user(?:name)?[=:]\s*([a-zA-Z0-9_.@-]+)", re.IGNORECASE)
STATUS_PATTERN = re.compile(r"\b(401|403)\b")


def _extract_ip(line: str) -> Optional[str]:
    match = IP_PATTERN.search(line)
    return match.group(0) if match else None


def _extract_user(line: str) -> Optional[str]:
    match = USER_PATTERN.search(line)
    return match.group(1) if match else None


def analyze_logs_for_unauthorized_access(logs: str, threshold: int = 5) -> Dict:
    lines = logs.splitlines()
    findings: List[UnauthorizedAccessFinding] = []
    failed_attempts_by_ip = defaultdict(int)

    unauthorized_markers = [
        "unauthorized",
        "access denied",
        "forbidden",
        "invalid token",
        "jwt expired",
        "failed login",
        "authentication failed",
        "permission denied",
    ]

    for idx, raw_line in enumerate(lines, start=1):
        line = raw_line.strip()
        if not line:
            continue

        lowered = line.lower()
        ip = _extract_ip(line)
        user = _extract_user(line)

        has_status = bool(STATUS_PATTERN.search(line))
        has_marker = any(marker in lowered for marker in unauthorized_markers)

        if has_status or has_marker:
            indicator = "HTTP 401/403" if has_status else "Auth failure marker"
            severity = "high" if ("forbidden" in lowered or "unauthorized" in lowered or "403" in line) else "medium"

            findings.append(
                UnauthorizedAccessFinding(
                    severity=severity,
                    line_number=idx,
                    indicator=indicator,
                    ip_address=ip,
                    username=user,
                    evidence=line,
                )
            )

            if ip:
                failed_attempts_by_ip[ip] += 1

    for ip, count in failed_attempts_by_ip.items():
        if count >= threshold:
            findings.append(
                UnauthorizedAccessFinding(
                    severity="high",
                    line_number=None,
                    indicator="Repeated unauthorized attempts from same IP",
                    ip_address=ip,
                    username=None,
                    evidence=f"Detected {count} unauthorized/failure events from {ip}.",
                )
            )

    high_events = sum(1 for finding in findings if finding.severity == "high")

    recommendations = [
        "Block or rate-limit suspicious IPs at gateway/WAF level.",
        "Enable MFA and rotate compromised credentials or tokens.",
        "Add alerting for repeated 401/403 spikes per IP/user.",
        "Review least-privilege IAM roles and endpoint authorization checks.",
    ]

    summary = (
        f"Processed {len(lines)} log lines and found {len(findings)} suspicious unauthorized-access event(s), "
        f"including {high_events} high-severity event(s)."
    )

    return {
        "total_lines": len(lines),
        "suspicious_events": len(findings),
        "high_severity_events": high_events,
        "findings": findings,
        "summary": summary,
        "recommendations": recommendations,
    }
