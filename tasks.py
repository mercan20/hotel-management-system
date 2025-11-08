"""Simple project task runner for common developer workflows."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def _venv_python() -> str:
    """Return the python executable from the local virtualenv if present."""
    if os.name == "nt":
        candidate = BASE_DIR / ".venv" / "Scripts" / "python.exe"
    else:
        candidate = BASE_DIR / ".venv" / "bin" / "python"
    if candidate.exists():
        return str(candidate)
    return sys.executable


def run_command(args: list[str], *, env: dict | None = None):
    """Run a subprocess and stream output."""
    result = subprocess.run(args, env=env or os.environ.copy(), cwd=BASE_DIR)
    result.check_returncode()


def task_runserver(host: str, port: str):
    """Start Django's development server."""
    python = _venv_python()
    run_command([python, "manage.py", "runserver", f"{host}:{port}"])


def task_test(pytest_args: list[str]):
    """Execute the pytest suite with HTML reporting."""
    python = _venv_python()
    run_command([python, "-m", "pytest", *pytest_args])


def main():
    parser = argparse.ArgumentParser(description="Project task runner")
    subparsers = parser.add_subparsers(dest="command", required=True)

    serve = subparsers.add_parser("serve", help="Start the Django dev server")
    serve.add_argument("--host", default="0.0.0.0")
    serve.add_argument("--port", default="8000")

    test = subparsers.add_parser("test", help="Run pytest (HTML report stored in reports/)")
    test.add_argument("pytest_args", nargs=argparse.REMAINDER, help="Additional arguments forwarded to pytest")

    args = parser.parse_args()

    if args.command == "serve":
        task_runserver(args.host, args.port)
    elif args.command == "test":
        extra = args.pytest_args or []
        task_test(extra)


if __name__ == "__main__":
    main()
