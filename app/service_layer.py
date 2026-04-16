from app.contracts import (
    AnalyzerAgent,
    DeploymentAgent,
    EvaluatorAgent,
    ExecutionAgent,
    FixAgent,
    LogAnalyzerAgent,
    ReviewAgent,
    TestGeneratorAgent,
)
from app.schemas import (
    AnalysisResponse,
    DeploymentResponse,
    EvaluationResponse,
    FixResponse,
    LogAnalysisResponse,
    ReviewDecisionResponse,
    ReviewFixResponse,
    TestGenerationResponse,
)


class CodeAnalyzerService:
    def __init__(
        self,
        execution_agent: ExecutionAgent,
        analyzer_agent: AnalyzerAgent,
        fix_agent: FixAgent,
        review_agent: ReviewAgent,
        test_generator_agent: TestGeneratorAgent,
        evaluator_agent: EvaluatorAgent,
        deployment_agent: DeploymentAgent,
        log_analyzer_agent: LogAnalyzerAgent,
    ) -> None:
        self.execution_agent = execution_agent
        self.analyzer_agent = analyzer_agent
        self.fix_agent = fix_agent
        self.review_agent = review_agent
        self.test_generator_agent = test_generator_agent
        self.evaluator_agent = evaluator_agent
        self.deployment_agent = deployment_agent
        self.log_analyzer_agent = log_analyzer_agent

    def execute_code(self, code: str):
        return self.execution_agent.execute(code)

    def analyze_code(self, code: str) -> AnalysisResponse:
        issues = self.analyzer_agent.analyze(code)
        high = sum(1 for issue in issues if issue.severity == "high")
        medium = sum(1 for issue in issues if issue.severity == "medium")
        low = sum(1 for issue in issues if issue.severity == "low")
        return AnalysisResponse(
            total_issues=len(issues),
            high_severity_issues=high,
            medium_severity_issues=medium,
            low_severity_issues=low,
            issues=issues,
        )

    def fix_code(self, code: str, issue_id: str | None) -> FixResponse:
        fixed_code, applied_fixes, skipped_issues = self.fix_agent.fix(code, issue_id)

        if issue_id and not applied_fixes and issue_id not in skipped_issues:
            raise LookupError(f"Issue id {issue_id} was not found in analyzer output for this code.")

        summary = (
            f"Applied {len(applied_fixes)} fix(es); skipped {len(skipped_issues)} issue(s). "
            "Review changes before execution."
        )
        return FixResponse(
            fixed_code=fixed_code,
            applied_fixes=applied_fixes,
            skipped_issues=skipped_issues,
            summary=summary,
        )

    def review_fix(
        self,
        original_code: str,
        fixed_code: str,
        applied_fixes,
        skipped_issues,
        reviewer,
    ) -> ReviewFixResponse:
        review_record = self.review_agent.create_review(
            original_code=original_code,
            fixed_code=fixed_code,
            applied_fixes=applied_fixes,
            skipped_issues=skipped_issues,
            reviewer=reviewer,
        )
        return ReviewFixResponse(**review_record)

    def review_decision(self, review_id: str, decision: str, reviewer: str, comments: str | None) -> ReviewDecisionResponse:
        try:
            decision_result = self.review_agent.decide_review(
                review_id=review_id,
                decision=decision,
                reviewer=reviewer,
                comments=comments,
            )
        except KeyError as exc:
            raise LookupError(str(exc)) from exc
        except ValueError as exc:
            raise RuntimeError(str(exc)) from exc

        return ReviewDecisionResponse(**decision_result)

    def generate_tests(self, code: str, issue_id: str | None, include_negative_tests: bool) -> TestGenerationResponse:
        suggested_file, generated_tests, pytest_code = self.test_generator_agent.generate(
            code=code,
            requested_issue_id=issue_id,
            include_negative_tests=include_negative_tests,
        )
        summary = (
            f"Generated {len(generated_tests)} test case(s). "
            "Review and adapt module imports before running pytest."
        )
        return TestGenerationResponse(
            suggested_test_file=suggested_file,
            framework="pytest",
            tests_count=len(generated_tests),
            generated_tests=generated_tests,
            pytest_code=pytest_code,
            summary=summary,
        )

    def evaluate_code(self, code: str) -> EvaluationResponse:
        report = self.evaluator_agent.evaluate(code)
        return EvaluationResponse(**report)

    def generate_deployment_plan(
        self,
        environment: str,
        platform: str,
        service_name: str,
        port: int,
        replicas: int,
        include_ci: bool,
    ) -> DeploymentResponse:
        artifacts, steps, security_checks, rollback_plan, summary = self.deployment_agent.plan(
            environment=environment,
            platform=platform,
            service_name=service_name,
            port=port,
            replicas=replicas,
            include_ci=include_ci,
        )
        return DeploymentResponse(
            environment=environment,
            platform=platform,
            service_name=service_name,
            artifacts=artifacts,
            steps=steps,
            security_checks=security_checks,
            rollback_plan=rollback_plan,
            summary=summary,
        )

    def analyze_logs(self, logs: str, threshold: int) -> LogAnalysisResponse:
        total_lines, suspicious_events, high_severity_events, findings, summary, recommendations = self.log_analyzer_agent.analyze_logs(
            logs=logs,
            threshold=threshold,
        )
        return LogAnalysisResponse(
            total_lines=total_lines,
            suspicious_events=suspicious_events,
            high_severity_events=high_severity_events,
            findings=findings,
            summary=summary,
            recommendations=recommendations,
        )
