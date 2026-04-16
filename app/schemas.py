from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, Field


class CodeRequest(BaseModel):
    code: str
    language: str = "python"


class ExecutionResponse(BaseModel):
    stdout: str
    stderr: str
    exit_code: int


class AnalysisRequest(BaseModel):
    code: str
    language: str = "python"


class AnalysisIssue(BaseModel):
    issue_id: str
    title: str
    severity: str
    category: str
    line: Optional[int] = None
    root_cause: str
    recommendation: str
    example_fix: str
    confidence: str


class AnalysisResponse(BaseModel):
    total_issues: int
    high_severity_issues: int
    medium_severity_issues: int
    low_severity_issues: int
    issues: List[AnalysisIssue]


class FixRequest(BaseModel):
    code: str
    language: str = "python"
    issue_id: Optional[str] = None


class AppliedFix(BaseModel):
    issue_id: str
    description: str
    reason: str


class FixResponse(BaseModel):
    fixed_code: str
    applied_fixes: List[AppliedFix]
    skipped_issues: List[str]
    summary: str


class ReviewFixRequest(BaseModel):
    original_code: str
    fixed_code: str
    applied_fixes: List[AppliedFix] = Field(default_factory=list)
    skipped_issues: List[str] = Field(default_factory=list)
    reviewer: Optional[str] = None


class ReviewFixResponse(BaseModel):
    review_id: str
    status: str
    summary: str
    risk_notes: List[str]
    checklist: List[str]
    diff_preview: str
    requires_human_approval: bool
    reviewer: Optional[str] = None
    comments: Optional[str] = None
    created_at: str
    decided_at: Optional[str] = None


class ReviewDecisionRequest(BaseModel):
    review_id: str
    decision: Literal["approve", "reject"]
    reviewer: str
    comments: Optional[str] = None


class ReviewDecisionResponse(BaseModel):
    review_id: str
    status: str
    reviewer: str
    comments: Optional[str] = None
    decided_at: str


class TestGenerationRequest(BaseModel):
    code: str
    language: str = "python"
    issue_id: Optional[str] = None
    include_negative_tests: bool = True


class GeneratedTestCase(BaseModel):
    test_name: str
    purpose: str
    mapped_issue_id: Optional[str] = None


class TestGenerationResponse(BaseModel):
    suggested_test_file: str
    framework: str
    tests_count: int
    generated_tests: List[GeneratedTestCase]
    pytest_code: str
    summary: str


class EvaluationRequest(BaseModel):
    code: str
    language: str = "python"


class ImprovementSuggestion(BaseModel):
    priority: str
    title: str
    rationale: str
    suggested_action: str


class EvaluationResponse(BaseModel):
    overall_score: int
    risk_level: str
    summary: str
    metrics: Dict[str, int]
    strengths: List[str]
    weaknesses: List[str]
    improvement_suggestions: List[ImprovementSuggestion]


class DeploymentRequest(BaseModel):
    environment: Literal["dev", "qa", "staging", "prod"] = "dev"
    platform: Literal["docker", "kubernetes", "vm"] = "docker"
    service_name: str = "code-analyzer"
    port: int = 8000
    replicas: int = 1
    include_ci: bool = True


class DeploymentStep(BaseModel):
    order: int
    title: str
    description: str
    command: Optional[str] = None


class DeploymentResponse(BaseModel):
    environment: str
    platform: str
    service_name: str
    artifacts: List[str]
    steps: List[DeploymentStep]
    security_checks: List[str]
    rollback_plan: List[str]
    summary: str


class LogAnalysisRequest(BaseModel):
    logs: str
    threshold: int = 5


class UnauthorizedAccessFinding(BaseModel):
    severity: str
    line_number: Optional[int] = None
    indicator: str
    ip_address: Optional[str] = None
    username: Optional[str] = None
    evidence: str


class LogAnalysisResponse(BaseModel):
    total_lines: int
    suspicious_events: int
    high_severity_events: int
    findings: List[UnauthorizedAccessFinding]
    summary: str
    recommendations: List[str]
