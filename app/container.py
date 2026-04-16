from app.agents import (
    PythonAnalyzerAgent,
    PythonDeploymentAgent,
    PythonEvaluatorAgent,
    PythonExecutionAgent,
    PythonFixAgent,
    PythonLogAnalyzerAgent,
    PythonReviewAgent,
    PythonTestGeneratorAgent,
)
from app.service_layer import CodeAnalyzerService


def build_default_service() -> CodeAnalyzerService:
    return CodeAnalyzerService(
        execution_agent=PythonExecutionAgent(),
        analyzer_agent=PythonAnalyzerAgent(),
        fix_agent=PythonFixAgent(),
        review_agent=PythonReviewAgent(),
        test_generator_agent=PythonTestGeneratorAgent(),
        evaluator_agent=PythonEvaluatorAgent(),
        deployment_agent=PythonDeploymentAgent(),
        log_analyzer_agent=PythonLogAnalyzerAgent(),
    )
