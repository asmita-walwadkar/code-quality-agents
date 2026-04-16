from typing import Dict, List, Optional, Protocol, Tuple

from app.schemas import (
    AnalysisIssue,
    AppliedFix,
    DeploymentStep,
    ExecutionResponse,
    GeneratedTestCase,
    UnauthorizedAccessFinding,
)


class ExecutionAgent(Protocol):
    def execute(self, code: str) -> ExecutionResponse:
        ...


class AnalyzerAgent(Protocol):
    def analyze(self, code: str) -> List[AnalysisIssue]:
        ...


class FixAgent(Protocol):
    def fix(self, code: str, requested_issue_id: Optional[str]) -> Tuple[str, List[AppliedFix], List[str]]:
        ...


class ReviewAgent(Protocol):
    def create_review(
        self,
        original_code: str,
        fixed_code: str,
        applied_fixes: List[AppliedFix],
        skipped_issues: List[str],
        reviewer: Optional[str],
    ) -> Dict:
        ...

    def decide_review(self, review_id: str, decision: str, reviewer: str, comments: Optional[str]) -> Dict:
        ...


class TestGeneratorAgent(Protocol):
    def generate(
        self,
        code: str,
        requested_issue_id: Optional[str],
        include_negative_tests: bool,
    ) -> Tuple[str, List[GeneratedTestCase], str]:
        ...


class EvaluatorAgent(Protocol):
    def evaluate(self, code: str) -> Dict:
        ...


class DeploymentAgent(Protocol):
    def plan(
        self,
        environment: str,
        platform: str,
        service_name: str,
        port: int,
        replicas: int,
        include_ci: bool,
    ) -> Tuple[List[str], List[DeploymentStep], List[str], List[str], str]:
        ...


class LogAnalyzerAgent(Protocol):
    def analyze_logs(self, logs: str, threshold: int) -> Tuple[int, int, int, List[UnauthorizedAccessFinding], str, List[str]]:
        ...
