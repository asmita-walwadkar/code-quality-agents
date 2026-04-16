# Code Execution + RCA Analyzer Agent

A FastAPI-based multi-agent backend for:
- safely executing Python code snippets
- analyzing Python code for potential bugs (RCA Agent)
- auto-fixing selected issues (Bug Fix Agent)
- human-in-the-loop approval for fixes (Review Agent)
- generating validation tests (Test Case Generator Agent)
- producing quality reports and improvements (Evaluator Agent)
- preparing environment-specific deployment plans (Deployment Agent)
- analyzing logs for unauthorized access indicators (Log Analyzer Agent)

## SOLID Architecture

This project follows SOLID-oriented structure:
- Single Responsibility: each module/agent has one focused responsibility.
- Open/Closed: add new agent implementations without changing API routes.
- Liskov Substitution: concrete agents can be swapped via shared contracts.
- Interface Segregation: small role-specific interfaces per agent type.
- Dependency Inversion: `main.py` depends on service + contracts, not concrete logic.

## Project Structure

```text
Code Analyzer/
  main.py                  # FastAPI routes (thin API layer)
  app/
    schemas.py             # Request/response models
    contracts.py           # Agent interfaces (Protocols)
    agents.py              # Concrete Python agent implementations
    service_layer.py       # Orchestration service using dependency injection
    container.py           # Default service wiring
    executor.py            # Code execution agent logic
    analyzer.py            # RCA detection logic
    fixer.py               # Bug Fix agent logic
    review.py              # Human-in-the-loop review workflow
    test_generator.py      # Test Case Generator logic
    evaluator.py           # Evaluator logic
    deployment.py          # Deployment planning logic
    log_analyzer.py        # Log analyzer logic
  tests/
    test_agents.py         # Unit tests for all agents
```

## Installation

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Run server:
   ```bash
   uvicorn main:app --reload
   ```

3. Open interfaces:
   - API docs: `http://127.0.0.1:8000/docs`
   - Project UI: `http://127.0.0.1:8000/ui`

4. Detailed technical document:
   - `ARCHITECTURE_AND_RUN_GUIDE.md`

## API Endpoints

- `POST /execute`
- `POST /analyze`
- `POST /fix`
- `POST /review-fix`
- `POST /review-decision`
- `POST /generate-tests`
- `POST /evaluate`
- `POST /deploy`
- `POST /analyze-logs`
- `GET /ui`
- `GET /`

### Review Agent (Human In The Loop)

1. Generate auto-fix via `/fix`.
2. Submit before/after code to `/review-fix` to create a pending review.
3. Human approves/rejects with `/review-decision`.

**POST** `/review-fix`

```json
{
  "original_code": "def run(cmd):\n    return eval(cmd)\n",
  "fixed_code": "from ast import literal_eval\n\ndef run(cmd):\n    return literal_eval(cmd)\n",
  "applied_fixes": [
    {
      "issue_id": "RCA-005",
      "description": "Applied automatic patch for RCA-005.",
      "reason": "Pattern-based fix matched and was updated in source code."
    }
  ],
  "skipped_issues": [],
  "reviewer": "asmita"
}
```

**POST** `/review-decision`

```json
{
  "review_id": "REV-1234567890",
  "decision": "approve",
  "reviewer": "asmita",
  "comments": "Looks good after test verification"
}
```

### Analyze Logs (Log Analyzer Agent)

**POST** `/analyze-logs`

```json
{
  "logs": "2026-03-29T10:11:01Z level=warn msg='Failed login' user=alice ip=10.1.1.5 status=401",
  "threshold": 3
}
```

The Log Analyzer detects patterns like:
- HTTP `401/403`
- `failed login`, `authentication failed`
- `unauthorized`, `access denied`, `forbidden`
- `invalid token`, `jwt expired`
- repeated suspicious attempts from same IP

### Deploy (Deployment Agent)

**POST** `/deploy`

```json
{
  "environment": "staging",
  "platform": "kubernetes",
  "service_name": "code-analyzer",
  "port": 8000,
  "replicas": 2,
  "include_ci": true
}
```

## Running Tests

```bash
pytest -q
```

## Notes

- Current runtime supports Python-focused analysis/fix/test/evaluation.
- Deployment Agent currently generates deployment plans and commands (safe planning mode).
- Review Agent enforces explicit human approval before marked as approved.
