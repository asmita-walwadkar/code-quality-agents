from app.analyzer import analyze_python_code
from app.deployment import build_deployment_plan
from app.evaluator import evaluate_python_code
from app.executor import execute_python_code
from app.fixer import fix_python_code
from app.log_analyzer import analyze_logs_for_unauthorized_access
from app.review import create_fix_review, decide_fix_review
from app.test_generator import generate_test_cases


class PythonExecutionAgent:
    def execute(self, code: str):
        return execute_python_code(code)


class PythonAnalyzerAgent:
    def analyze(self, code: str):
        return analyze_python_code(code)


class PythonFixAgent:
    def fix(self, code: str, requested_issue_id):
        return fix_python_code(code, requested_issue_id)


class PythonReviewAgent:
    def create_review(self, original_code, fixed_code, applied_fixes, skipped_issues, reviewer):
        return create_fix_review(
            original_code=original_code,
            fixed_code=fixed_code,
            applied_fixes=applied_fixes,
            skipped_issues=skipped_issues,
            reviewer=reviewer,
        )

    def decide_review(self, review_id, decision, reviewer, comments):
        return decide_fix_review(
            review_id=review_id,
            decision=decision,
            reviewer=reviewer,
            comments=comments,
        )


class PythonTestGeneratorAgent:
    def generate(self, code: str, requested_issue_id, include_negative_tests: bool):
        return generate_test_cases(code, requested_issue_id, include_negative_tests)


class PythonEvaluatorAgent:
    def evaluate(self, code: str):
        return evaluate_python_code(code)


class PythonDeploymentAgent:
    def plan(
        self,
        environment: str,
        platform: str,
        service_name: str,
        port: int,
        replicas: int,
        include_ci: bool,
    ):
        return build_deployment_plan(
            environment=environment,
            platform=platform,
            service_name=service_name,
            port=port,
            replicas=replicas,
            include_ci=include_ci,
        )


class PythonLogAnalyzerAgent:
    def analyze_logs(self, logs: str, threshold: int):
        report = analyze_logs_for_unauthorized_access(logs=logs, threshold=threshold)
        return (
            report["total_lines"],
            report["suspicious_events"],
            report["high_severity_events"],
            report["findings"],
            report["summary"],
            report["recommendations"],
        )
