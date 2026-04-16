import os
import subprocess
import sys
import tempfile

from app.schemas import ExecutionResponse


def execute_python_code(code: str) -> ExecutionResponse:
    with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as handle:
        handle.write(code)
        temp_file = handle.name

    try:
        result = subprocess.run(
            [sys.executable, temp_file],
            capture_output=True,
            text=True,
            timeout=30,
        )
        return ExecutionResponse(
            stdout=result.stdout,
            stderr=result.stderr,
            exit_code=result.returncode,
        )
    except subprocess.TimeoutExpired:
        return ExecutionResponse(
            stdout="",
            stderr="Execution timed out after 30 seconds",
            exit_code=-1,
        )
    finally:
        os.unlink(temp_file)
