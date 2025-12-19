import subprocess
from pathlib import Path
import sys


def run(cmd: list[str]) -> int:
    p = subprocess.run(cmd)
    return p.returncode


def main() -> int:
    reports = Path("reports")
    reports.mkdir(parents=True, exist_ok=True)
    ui_cmd = ["pytest", "tests/ui", "--html", str(reports / "ui.html"), "-q"]
    api_cmd = ["pytest", "tests/api", "--html", str(reports / "api.html"), "-q"]
    rc1 = run(ui_cmd)
    rc2 = run(api_cmd)
    return rc1 or rc2


if __name__ == "__main__":
    sys.exit(main())
