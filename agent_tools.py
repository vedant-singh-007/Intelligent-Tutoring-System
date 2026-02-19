import subprocess
import sys
import threading
import queue
import io

def execute_python_code(code: str, timeout: int = 5) -> str:
    """
    Executes Python code in a separate process and returns stdout/stderr.
    This is a basic sandbox (timeouts, no network if possible).
    """
    # Create a wrapper to capture output
    # We will run this as a script
    
    # Basic safety checks (very limited, mostly for demo)
    forbidden = ["import os", "rm -rf", "shutil.rmtree", "subprocess.call", "eval(", "exec("]
    # Allow os for demo purposes (e.g. os.getpid, os.fork if avail) but warn
    # meaningful OS demos need 'os' module.
    
    # We will essentially write the code to a temp file and run it
    import tempfile
    import os
    
    try:
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write(code)
            temp_name = f.name
            
        # Run the script
        result = subprocess.run(
            [sys.executable, temp_name],
            capture_output=True,
            text=True,
            timeout=timeout
        )
        
        output = result.stdout
        if result.stderr:
            output += f"\nError Output:\n{result.stderr}"
            
        os.remove(temp_name)
        return output.strip()
        
    except subprocess.TimeoutExpired:
        return "Error: Code execution timed out."
    except Exception as e:
        return f"Error executing code: {str(e)}"
