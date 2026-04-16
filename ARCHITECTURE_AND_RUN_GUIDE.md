# Architecture and Run Guide

## Purpose
This project is a multi-agent Code Analyzer backend built with FastAPI. It analyzes code, suggests/fixes issues, supports human approval, generates tests, evaluates quality, prepares deployment plans, and analyzes logs for unauthorized access.

## How the code runs
1. `main.py` starts FastAPI and exposes HTTP endpoints.
2. `main.py` builds a service via `app/container.py`.
3. `app/container.py` wires concrete agent implementations from `app/agents.py`.
4. `app/service_layer.py` orchestrates business logic by calling agents through interfaces in `app/contracts.py`.
5. Agent-specific modules perform focused work:
   - `app/analyzer.py`: RCA checks
   - `app/fixer.py`: auto-fix transforms
   - `app/review.py`: human-in-the-loop review state and decisions
   - `app/test_generator.py`: pytest template generation
   - `app/evaluator.py`: scoring and improvement recommendations
   - `app/deployment.py`: deployment planning
   - `app/log_analyzer.py`: unauthorized access detection from logs
   - `app/executor.py`: subprocess code execution

## Endpoints and flow
- `POST /execute`: run Python snippet
- `POST /analyze`: detect issues + RCA
- `POST /fix`: apply supported auto-fixes
- `POST /review-fix`: create pending human review for fix
- `POST /review-decision`: approve/reject review
- `POST /generate-tests`: generate pytest test templates
- `POST /evaluate`: generate quality report
- `POST /deploy`: build environment/platform deployment plan
- `POST /analyze-logs`: detect unauthorized/suspicious log events
- `GET /`: health and endpoint list
- `GET /ui`: browser dashboard for all agents

Recommended fix lifecycle:
1. Analyze code (`/analyze`)
2. Auto-fix (`/fix`)
3. Human approval (`/review-fix` -> `/review-decision`)
4. Generate tests (`/generate-tests`)
5. Evaluate (`/evaluate`)

## SOLID mapping in this codebase
- Single Responsibility: each agent module handles one domain.
- Open/Closed: new agent class can be added without changing core orchestration.
- Liskov Substitution: concrete agents implement shared contracts and are swappable.
- Interface Segregation: separate protocol per agent responsibility.
- Dependency Inversion: `main.py` and `service_layer.py` depend on protocols, not low-level details.

## Run locally
```powershell
cd "c:\Asmita\Capstone Project\Code Analyzer"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --reload
```

Open:
- Swagger API docs: `http://127.0.0.1:8000/docs`
- Custom UI: `http://127.0.0.1:8000/ui`

## Test locally
```powershell
pytest -q
```

## Notes
- Review Agent state is in-memory (`app/review.py`), so review IDs reset when server restarts.
- Deployment Agent currently returns plans and commands (planning mode), not execution.
