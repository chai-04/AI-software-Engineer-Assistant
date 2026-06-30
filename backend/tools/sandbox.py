import sys
import subprocess
import tempfile
import os
from ..utils.logger import setup_logger

logger = setup_logger("sandbox_tool")

def execute_python_code(code: str, timeout_seconds: int = 5) -> dict:
    """
    Executes Python code in a sandboxed subprocess and returns stdout, stderr, and exit code.
    """
    logger.info("Initiating sandboxed Python execution")
    
    # Create temporary file inside workspace to execute
    with tempfile.NamedTemporaryFile(suffix=".py", delete=False, mode="w", encoding="utf-8") as temp_file:
        temp_file.write(code)
        temp_path = temp_file.name

    try:
        # Run code under current python interpreter in a subprocess
        result = subprocess.run(
            [sys.executable, temp_path],
            capture_output=True,
            text=True,
            timeout=timeout_seconds
        )
        
        return {
            "success": result.returncode == 0,
            "exit_code": result.returncode,
            "stdout": result.stdout,
            "stderr": result.stderr
        }
    except subprocess.TimeoutExpired:
        logger.warning("Code execution exceeded limits and timed out.")
        return {
            "success": False,
            "exit_code": -1,
            "stdout": "",
            "stderr": f"Execution Timed Out after {timeout_seconds} seconds."
        }
    except Exception as e:
        logger.error(f"Error executing python code: {e}")
        return {
            "success": False,
            "exit_code": -2,
            "stdout": "",
            "stderr": f"Sandbox error: {str(e)}"
        }
    finally:
        # Clean up temporary execution file
        if os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except Exception:
                pass
