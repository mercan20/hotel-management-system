from pathlib import Path

def pytest_configure(config):
    reports_dir = Path("reports")
    reports_dir.mkdir(parents=True, exist_ok=True)
