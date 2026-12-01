from pathlib import Path
import subprocess
import sys


def resolve_venv_python(project_dir: Path) -> Path:
    venv_python = project_dir / "venv" / "Scripts" / "python.exe"
    if not venv_python.exists():
        print(f"Error: Virtual environment Python not found at {venv_python}")
        sys.exit(1)

    current_exe = Path(sys.executable).resolve()
    target_exe = venv_python.resolve()
    if current_exe != target_exe:
        print(
            "Error: Run this script using the venv interpreter so installs stay inside venv:\n"
            f"  {venv_python} installreq.py"
        )
        sys.exit(1)

    return target_exe


def load_requirements(req_path: Path) -> list[str]:
    packages: list[str] = []
    for raw_line in req_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if " #" in line:
            line = line.split(" #", 1)[0].strip()
        packages.append(line)
    return packages


def install_one_by_one(req_file: str = "requirements.txt") -> None:
    project_dir = Path(__file__).resolve().parent
    venv_python = resolve_venv_python(project_dir)

    req_path = project_dir / req_file
    if not req_path.exists():
        print(f"Error: {req_path} not found.")
        sys.exit(1)

    packages = load_requirements(req_path)
    installed: list[str] = []
    failed: list[tuple[str, str]] = []

    total = len(packages)
    for idx, pkg in enumerate(packages, start=1):
        print(f"\n[{idx}/{total}] Installing in venv: {pkg}")
        cmd = [
            str(venv_python),
            "-m",
            "pip",
            "install",
            "--require-virtualenv",
            "--upgrade-strategy",
            "only-if-needed",
            pkg,
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)

        if result.returncode == 0:
            print(f"[OK] {pkg}")
            installed.append(pkg)
        else:
            err_lines = [
                ln.strip() for ln in result.stderr.splitlines() if ln.strip()
            ]
            reason = err_lines[-1] if err_lines else "Installation failed"
            print(f"[FAIL] {pkg} -> {reason}")
            failed.append((pkg, reason))

    print("\n" + "=" * 60)
    print(f"INSTALLED IN VENV ({len(installed)}):")
    print("=" * 60)
    for pkg in installed:
        print(f"  + {pkg}")

    print("\n" + "=" * 60)
    print(f"DID NOT INSTALL ({len(failed)}):")
    print("=" * 60)
    for pkg, reason in failed:
        print(f"  - {pkg}  ({reason})")


if __name__ == "__main__":
    install_one_by_one()