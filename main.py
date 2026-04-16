from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

from app.container import build_default_service
from app.schemas import (
    AnalysisRequest,
    AnalysisResponse,
    CodeRequest,
    DeploymentRequest,
    DeploymentResponse,
    EvaluationRequest,
    EvaluationResponse,
    ExecutionResponse,
    FixRequest,
    FixResponse,
    LogAnalysisRequest,
    LogAnalysisResponse,
    ReviewDecisionRequest,
    ReviewDecisionResponse,
    ReviewFixRequest,
    ReviewFixResponse,
    TestGenerationRequest,
    TestGenerationResponse,
)

print("Starting Code Execution Agent...")
app = FastAPI(
    title="Code Execution + RCA Analyzer Agent",
    description=(
        "Execute code snippets, analyze Python code for potential bugs, auto-fix selected issues, "
        "review fixes with human approval, generate validation tests, evaluate quality, plan deployment, and analyze logs"
    ),
)

service = build_default_service()
UI_FILE = Path(__file__).resolve().parent / "ui" / "index.html"


@app.post("/execute", response_model=ExecutionResponse)
async def execute_code(request: CodeRequest):
    if request.language != "python":
        raise HTTPException(status_code=400, detail="Only Python execution is supported for now")
    return service.execute_code(request.code)


@app.post("/analyze", response_model=AnalysisResponse)
async def analyze_code(request: AnalysisRequest):
    if request.language != "python":
        raise HTTPException(status_code=400, detail="Only Python analysis is supported for now")
    return service.analyze_code(request.code)


@app.post("/fix", response_model=FixResponse)
async def fix_code(request: FixRequest):
    if request.language != "python":
        raise HTTPException(status_code=400, detail="Only Python auto-fix is supported for now")
    try:
        return service.fix_code(request.code, request.issue_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/review-fix", response_model=ReviewFixResponse)
async def review_fix(request: ReviewFixRequest):
    return service.review_fix(
        original_code=request.original_code,
        fixed_code=request.fixed_code,
        applied_fixes=request.applied_fixes,
        skipped_issues=request.skipped_issues,
        reviewer=request.reviewer,
    )


@app.post("/review-decision", response_model=ReviewDecisionResponse)
async def review_decision(request: ReviewDecisionRequest):
    try:
        return service.review_decision(
            review_id=request.review_id,
            decision=request.decision,
            reviewer=request.reviewer,
            comments=request.comments,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/generate-tests", response_model=TestGenerationResponse)
async def generate_tests(request: TestGenerationRequest):
    if request.language != "python":
        raise HTTPException(status_code=400, detail="Only Python test generation is supported for now")
    return service.generate_tests(
        code=request.code,
        issue_id=request.issue_id,
        include_negative_tests=request.include_negative_tests,
    )


@app.post("/evaluate", response_model=EvaluationResponse)
async def evaluate_code(request: EvaluationRequest):
    if request.language != "python":
        raise HTTPException(status_code=400, detail="Only Python evaluation is supported for now")
    return service.evaluate_code(request.code)


@app.post("/deploy", response_model=DeploymentResponse)
async def deployment_plan(request: DeploymentRequest):
    return service.generate_deployment_plan(
        environment=request.environment,
        platform=request.platform,
        service_name=request.service_name,
        port=request.port,
        replicas=request.replicas,
        include_ci=request.include_ci,
    )


@app.post("/analyze-logs", response_model=LogAnalysisResponse)
async def analyze_logs(request: LogAnalysisRequest):
    return service.analyze_logs(logs=request.logs, threshold=request.threshold)


@app.get("/")
async def root():
    return {
        "message": "Code Execution + RCA Analyzer Agent is running",
        "endpoints": [
            "/execute",
            "/analyze",
            "/fix",
            "/review-fix",
            "/review-decision",
            "/generate-tests",
            "/evaluate",
            "/deploy",
            "/analyze-logs",
            "/ui",
        ],
    }


@app.get("/ui")
async def ui():
    if not UI_FILE.exists():
        raise HTTPException(status_code=404, detail="UI file not found. Expected ui/index.html")
    return FileResponse(UI_FILE)
