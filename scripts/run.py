#!/usr/bin/env python3
"""
Universal runner for NotebookLM skill scripts
Ensures all scripts run with the correct virtual environment
"""

import os
import sys
import subprocess
from pathlib import Path


def get_venv_python():
    """Get the virtual environment Python executable"""
    skill_dir = Path(__file__).parent.parent
    venv_dir = skill_dir / ".venv"

    if os.name == 'nt':  # Windows
        venv_python = venv_dir / "Scripts" / "python.exe"
    else:  # Unix/Linux/Mac
        venv_python = venv_dir / "bin" / "python"

    return venv_python


def ensure_venv():
    """Ensure virtual environment exists"""
    skill_dir = Path(__file__).parent.parent
    venv_dir = skill_dir / ".venv"
    setup_script = skill_dir / "scripts" / "setup_environment.py"

    # Check if venv exists
    if not venv_dir.exists():
        print("🔧 First-time setup: Creating virtual environment...")
        print("   This may take a minute...")

        # Run setup with system Python
        result = subprocess.run([sys.executable, str(setup_script)])
        if result.returncode != 0:
            print("❌ Failed to set up environment")
            sys.exit(1)

        print("✅ Environment ready!")

    return get_venv_python()


# Whitelist of allowed scripts - prevents arbitrary script execution
ALLOWED_SCRIPTS = {
    'ask_question.py',
    'auth_manager.py',
    'notebook_manager.py',
    'session_manager.py',
    'cleanup_manager.py',
    'setup_environment.py',
}


def validate_script_name(script_name: str) -> str:
    """
    Validate and sanitize script name to prevent command injection and path traversal.

    Args:
        script_name: The script name provided by the user

    Returns:
        Validated script name

    Raises:
        ValueError: If script name is invalid or not in whitelist
    """
    # Remove any path components to prevent traversal (../../etc/passwd)
    script_name = os.path.basename(script_name)

    # Handle "scripts/" prefix if someone passes it
    if script_name.startswith('scripts/'):
        script_name = script_name[8:]

    # Ensure .py extension
    if not script_name.endswith('.py'):
        script_name += '.py'

    # Whitelist validation - critical security check
    if script_name not in ALLOWED_SCRIPTS:
        raise ValueError(f"Script '{script_name}' is not allowed. Use one of: {', '.join(sorted(ALLOWED_SCRIPTS))}")

    return script_name


def main():
    """Main runner"""
    if len(sys.argv) < 2:
        print("Usage: python run.py <script_name> [args...]")
        print("\nAvailable scripts:")
        for script in sorted(ALLOWED_SCRIPTS):
            print(f"  {script}")
        sys.exit(1)

    # Validate script name (prevents path traversal and command injection)
    try:
        script_name = validate_script_name(sys.argv[1])
    except ValueError as e:
        print(f"❌ {e}")
        sys.exit(1)

    script_args = sys.argv[2:]

    # Get script path - now safe because script_name is validated
    skill_dir = Path(__file__).parent.parent
    script_path = skill_dir / "scripts" / script_name

    if not script_path.exists():
        print(f"❌ Script not found: {script_name}")
        sys.exit(1)

    # Ensure venv exists and get Python executable
    venv_python = ensure_venv()

    # Build command
    cmd = [str(venv_python), str(script_path)] + script_args

    # Run the script
    try:
        result = subprocess.run(cmd)
        sys.exit(result.returncode)
    except KeyboardInterrupt:
        print("\n⚠️ Interrupted by user")
        sys.exit(130)
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()