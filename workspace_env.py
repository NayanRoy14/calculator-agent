import os
import subprocess
import sys
from typing import List, Dict, Any

class WorkspaceEnv:
    """
    Manages safe file operations and script execution in the workspace directory.
    Prevents agents from reading/writing the framework's own system files.
    """
    def __init__(self, base_dir: str = "."):
        self.base_dir = os.path.abspath(base_dir)
        # Exclude framework files from agent visibility
        self.system_files = {
            "requirements.txt",
            "config.py",
            "workspace_env.py",
            "agent.py",
            "orchestrator.py",
            "main.py",
            ".env",
            ".env.example",
            "task.md",
            "implementation_plan.md",
            "walkthrough.md"
        }
        self.system_dirs = {
            "__pycache__",
            ".git",
            ".gemini",
            "brain"
        }

    def _is_safe_path(self, filename: str) -> bool:
        """Checks if the path is within the workspace and is not a system file/folder."""
        abs_path = os.path.abspath(os.path.join(self.base_dir, filename))
        # Ensure it's inside base_dir
        if not abs_path.startswith(self.base_dir):
            return False
        
        # Check if any path component is in system_dirs or matches system_files
        rel_path = os.path.relpath(abs_path, self.base_dir)
        parts = rel_path.split(os.sep)
        
        for part in parts:
            if part in self.system_dirs or part in self.system_files:
                return False
        return True

    def list_files(self) -> List[str]:
        """Lists files that are part of the agent project (excluding system files)."""
        project_files = []
        for root, dirs, files in os.walk(self.base_dir):
            # Prune system directories in-place
            dirs[:] = [d for d in dirs if d not in self.system_dirs]
            
            for file in files:
                if file in self.system_files:
                    continue
                abs_path = os.path.join(root, file)
                rel_path = os.path.relpath(abs_path, self.base_dir)
                project_files.append(rel_path)
        return project_files

    def read_file(self, filename: str) -> str:
        """Reads a project file. Returns error message if forbidden or missing."""
        if not self._is_safe_path(filename):
            return f"Error: Access denied to system file '{filename}'."
        
        path = os.path.join(self.base_dir, filename)
        if not os.path.exists(path):
            return f"Error: File '{filename}' does not exist."
            
        try:
            with open(path, "r", encoding="utf-8") as f:
                return f.read()
        except Exception as e:
            return f"Error reading file '{filename}': {str(e)}"

    def write_file(self, filename: str, content: str) -> str:
        """Writes content to a project file. Creates directories if needed."""
        if not self._is_safe_path(filename):
            return f"Error: Access denied. Cannot write to system path '{filename}'."
            
        path = os.path.join(self.base_dir, filename)
        # Ensure parent directories exist
        os.makedirs(os.path.dirname(path), exist_ok=True)
        
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
            return f"Success: File '{filename}' written successfully."
        except Exception as e:
            return f"Error writing file '{filename}': {str(e)}"

    def delete_file(self, filename: str) -> str:
        """Deletes a project file."""
        if not self._is_safe_path(filename):
            return f"Error: Access denied. Cannot delete system path '{filename}'."
            
        path = os.path.join(self.base_dir, filename)
        if not os.path.exists(path):
            return f"Error: File '{filename}' does not exist."
            
        try:
            os.remove(path)
            return f"Success: File '{filename}' deleted successfully."
        except Exception as e:
            return f"Error deleting file '{filename}': {str(e)}"

    def execute_python_script(self, filename: str, args: List[str] = None) -> Dict[str, Any]:
        """Runs a project Python script and captures its output and exit code."""
        if not self._is_safe_path(filename):
            return {
                "success": False,
                "stdout": "",
                "stderr": f"Error: Access denied. Cannot execute system path '{filename}'.",
                "exit_code": -1
            }
            
        path = os.path.join(self.base_dir, filename)
        if not os.path.exists(path):
            return {
                "success": False,
                "stdout": "",
                "stderr": f"Error: File '{filename}' does not exist.",
                "exit_code": -1
            }
            
        cmd = [sys.executable, path]
        if args:
            cmd.extend(args)
            
        try:
            # Execute python script in workspace directory
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                cwd=self.base_dir,
                timeout=30 # Prevent infinite loops
            )
            return {
                "success": result.returncode == 0,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "exit_code": result.returncode
            }
        except subprocess.TimeoutExpired as e:
            return {
                "success": False,
                "stdout": e.stdout or "",
                "stderr": f"Error: Script execution timed out (limit: 30s).\n{e.stderr or ''}",
                "exit_code": -2
            }
        except Exception as e:
            return {
                "success": False,
                "stdout": "",
                "stderr": f"Error executing script: {str(e)}",
                "exit_code": -1
            }
