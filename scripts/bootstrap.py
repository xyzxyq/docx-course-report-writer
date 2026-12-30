#!/usr/bin/env python3
"""Prepare the private Python environment and prove the requested export routes."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
FORMATS = ("docx", "typst", "latex")
CORE = """import docx, pymupdf, pypdfium2, sqlite3
from docx.document import Document
from PIL import Image, ImageDraw
assert hasattr(Document, 'comments') and hasattr(Document, 'iter_inner_content')
with pymupdf.open() as pdf:
    pdf.new_page()
    assert pdf[0].get_pixmap().width > 0
"""


def prepare_python(venv):
    python = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not python.is_file():
        if venv.exists() and (not venv.is_dir() or any(venv.iterdir())):
            raise ValueError(f"Keeping nonempty {venv}. Choose a fresh --venv.")
        subprocess.run([sys.executable, "-m", "venv", str(venv)], check=True, timeout=180)
    check = ("import sys; sys.exit(0 if sys.version_info >= (3, 10) "
             "and sys.prefix != sys.base_prefix else 1)")
    if not (venv / "pyvenv.cfg").is_file() or subprocess.run([python, "-c", check], timeout=20).returncode:
        raise ValueError(f"Invalid Python environment at {venv}. Choose a fresh --venv.")
    if subprocess.run([python, "-m", "pip", "--version"], capture_output=True, timeout=20).returncode:
        subprocess.run([python, "-m", "ensurepip"], check=True, timeout=120)
    if subprocess.run([python, "-c", CORE], capture_output=True, timeout=40).returncode:
        subprocess.run([python, "-m", "pip", "install", "--disable-pip-version-check", "--timeout", "30",
                        "--retries", "2", "-r", ROOT / "requirements.txt"], check=True, timeout=600)
        subprocess.run([python, "-c", CORE], check=True, timeout=40)
    subprocess.run([python, "-m", "pip", "check"], check=True, timeout=90)
    return python


def verify(python, fmt, office):
    cmd = [python, "-X", "utf8", ROOT / "scripts/check_environment.py", "--format", fmt,
           "--office", office, "--verify", "--json"]
    result = subprocess.run(cmd, capture_output=True, encoding="utf-8", errors="replace", timeout=720)
    try:
        detail = json.loads(result.stdout)["routes"][fmt]
        if result.returncode and detail["verification"]["ok"]:
            raise ValueError
        return detail
    except (ValueError, KeyError, TypeError) as exc:
        raise ValueError(f"Probe failed ({result.returncode}): {result.stderr[-1400:]}") from exc


def install_missing(venv, fmt, detail, office, allow_system):
    import portable_tools
    if fmt == "docx":
        if office not in ("auto", "libreoffice"):
            raise ValueError(f"Repair the requested {office} COM interface. No substitution allowed.")
        if any(c["name"] == "libreoffice" for c in detail["office_candidates"]):
            raise ValueError("LibreOffice is present. Check the export error before reinstalling.")
        if not allow_system:
            raise ValueError("No working DOCX exporter. Supply portable LibreOffice or authorize "
                             "--allow-system-install (-AllowSystemInstall) for LibreOffice via winget.")
        portable_tools.libreoffice()
    elif fmt == "typst":
        if needs_cjk(detail):
            portable_tools.noto(venv)
        else:
            portable_tools.typst(venv)
    else:
        portable_tools.tinytex(venv)


def needs_cjk(detail):
    return detail["available"] and "Typst 缺少" in detail["verification"].get("error", "")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    parser.add_argument("--venv", type=Path, default=home / "venvs/duedone")
    parser.add_argument("--format", action="append", choices=(*FORMATS, "all"), default=[])
    parser.add_argument("--office", choices=["auto", "word", "wps", "libreoffice"], default="auto")
    parser.add_argument("--allow-system-install", action="store_true", help="Allow winget LibreOffice on Windows")
    args = parser.parse_args()
    venv = args.venv.expanduser().resolve()
    os.environ["PYTHONUTF8"] = "1"
    errors = (OSError, ValueError, subprocess.SubprocessError)
    try:
        python = prepare_python(venv)
    except errors as exc:
        print(f"Python setup failed. Check Python 3.10+, venv, pip index or local wheels. {exc}", file=sys.stderr)
        return 2
    print(f"Core ready: {python}", flush=True)
    formats = FORMATS if "all" in args.format else list(dict.fromkeys(args.format))
    if not formats:
        print("No format requested. Run again with --format docx, typst, latex or all before export.")
    failed = False
    for fmt in formats:
        try:
            print(f"Testing {fmt} ...", flush=True)
            detail = verify(python, fmt, args.office)
            if not detail["verification"]["ok"] and os.name == "nt":
                print(detail["verification"]["error"], file=sys.stderr, flush=True)
                install_missing(venv, fmt, detail, args.office, args.allow_system_install)
                detail = verify(python, fmt, args.office)
                if (fmt == "typst" and needs_cjk(detail)
                        and not (venv / "fonts/noto-sc").exists()):
                    install_missing(venv, fmt, detail, args.office, args.allow_system_install)
                    detail = verify(python, fmt, args.office)
            print(json.dumps({fmt: detail["verification"]}, ensure_ascii=False), flush=True)
            failed |= not detail["verification"]["ok"]
        except Exception as exc:
            print(f"{fmt} setup failed: {exc}", file=sys.stderr)
            failed = True
    return 3 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
