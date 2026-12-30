#!/usr/bin/env python3
"""Environment probe for DOCX/Latex/Typst report output routes."""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any


def _which(cmd: str) -> str | None:
    return shutil.which(cmd)


def find_soffice() -> str | None:
    if platform.system() == "Windows":
        # The console launcher waits for conversion and forwards diagnostics.
        office = _which("soffice.com") or _which("soffice") or _which("libreoffice")
        if office:
            return office
        for key in ("ProgramW6432", "ProgramFiles", "ProgramFiles(x86)"):
            if base := os.environ.get(key):
                for name in ("soffice.com", "soffice.exe"):
                    path = Path(base) / "LibreOffice" / "program" / name
                    if path.is_file():
                        return str(path)
        return None
    office = _which("soffice") or _which("libreoffice")
    mac_app = Path("/Applications/LibreOffice.app/Contents/MacOS/soffice")
    return office or (str(mac_app) if mac_app.is_file() else None)


def _has_wsl() -> bool:
    return platform.system() == "Windows" and bool(_which("wsl"))


def _run_version(cmd: str) -> tuple[bool, str]:
    exe = _which(cmd)
    if not exe:
        return False, "missing"
    try:
        out = subprocess.run([exe, "--version"], capture_output=True, encoding="utf-8",
                             errors="replace", check=False, timeout=5)
        lines = (out.stdout or out.stderr or "").strip().splitlines()
        line = next((line for line in lines if cmd.lower() in line.lower()), lines[0] if lines else "")
        return out.returncode == 0, line[:140] or f"exit={out.returncode}, no version text"
    except Exception as exc:  # pragma: no cover - defensive for platform/runtime failures
        return False, f"present: {exe} (version query failed: {exc})"


def _is_docx_ready() -> tuple[bool, str]:
    try:
        from docx.document import Document
        if not hasattr(Document, "comments") or not hasattr(Document, "iter_inner_content"):
            return False, "Use python-docx>=1.2 for document inspection and comments"
        return True, "python-docx available"
    except Exception as exc:
        return False, f"python-docx not importable: {exc}"


def _check_docx_route() -> dict[str, Any]:
    from office_export import exporters
    available, detail = _is_docx_ready()
    candidates = [{"name": name, "command": cmd, "progid": progid} for name, cmd, progid in exporters()]
    return {
        "office_candidates": candidates,
        "export_candidate_found": bool(candidates),
        "available": available,
        "status": detail,
        "scope": "generation dependency only; no field/layout verification",
        "finalization_verified": False,
        "optional_pdf_svg_dependency_found": importlib.util.find_spec("pymupdf") is not None,
        "pdf_preview_dependency_found": importlib.util.find_spec("pypdfium2") is not None,
        "commands": {
            "python": sys.executable,
            "python-docx": available,
        },
    }


def _check_latex_route() -> dict[str, Any]:
    latexmk_ok, latexmk_info = _run_version("latexmk")
    xelatex_ok, xelatex_info = _run_version("xelatex")

    core_ok = latexmk_ok and xelatex_ok

    return {
        "available": core_ok,
        "status": (
            "commands respond; template/fonts/build not verified" if core_ok else "latex toolchain incomplete"
        ),
        "commands": {
            "latexmk": latexmk_ok,
            "xelatex": xelatex_ok,
        },
        "details": {
            "latexmk": latexmk_info,
            "xelatex": xelatex_info,
        },
    }


def _check_typst_route() -> dict[str, Any]:
    typst_ok, typst_info = _run_version("typst")
    return {
        "available": typst_ok,
        "status": "command responds; template/fonts/build not verified" if typst_ok else "typst not available",
        "commands": {
            "typst": typst_ok,
        },
        "details": {
            "typst": typst_info,
        },
    }


@dataclass
class EnvironmentReport:
    platform: str
    release: str
    host: str
    has_wsl: bool
    routes: dict[str, dict[str, Any]]

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False, indent=2)


def build_report(formats: list[str]) -> EnvironmentReport:
    route_checks = {
        "docx": _check_docx_route,
        "latex": _check_latex_route,
        "typst": _check_typst_route,
    }

    routes: dict[str, dict[str, Any]] = {}
    for fmt in formats:
        checker = route_checks.get(fmt)
        if checker is None:
            routes[fmt] = {"available": False, "status": "unsupported format"}
        else:
            routes[fmt] = checker()
            review = {"PyMuPDF": importlib.util.find_spec("pymupdf") is not None,
                      "Pillow": importlib.util.find_spec("PIL") is not None}
            if fmt == "docx":
                review.update(LibreOffice=bool(find_soffice()),
                              pypdfium2=importlib.util.find_spec("pypdfium2") is not None)
            routes[fmt]["review_dependencies"] = review

    return EnvironmentReport(
        platform=platform.system(),
        release=platform.platform(),
        host=platform.node(),
        has_wsl=bool(_has_wsl()),
        routes=routes,
    )


def verify(fmt, office):
    """Run the real exporter on a bundled fixture without publishing or opening a browser."""
    root = Path(__file__).resolve().parents[1]
    sample = {"docx": "examples/feedback/draft.docx", "latex": "skill-assets/latex/main.tex",
              "typst": "skill-assets/typst/main.typ"}[fmt]
    try:
        import pymupdf
        from PIL import Image
        from review_pages import snapshot
        with tempfile.TemporaryDirectory(prefix="duedone-verify-") as tmp:
            folder = Path(tmp)
            cmd = [sys.executable, "-X", "utf8", str(root / "scripts/live_review.py"), "export",
                   "--source", str(root / sample), "--output", str(folder / "中文 test"), "--office", office]
            result = subprocess.run(cmd, capture_output=True, encoding="utf-8", errors="replace", timeout=660)
            if result.returncode:
                error = result.stderr.strip()
                try:
                    error = json.loads(error)["error"]
                except (ValueError, TypeError, KeyError):
                    pass
                raise RuntimeError(error if len(error) < 2400 else error[:400] + " ... " + error[-1900:])
            pair = json.loads(result.stdout)
            pdf = Path(pair["pdf"])
            version = snapshot(folder, pdf, None)
            with Image.open(folder / version["dir"] / "page-1.png") as image:
                image.verify()
            with pymupdf.open(pdf) as doc:
                if "课程报告" not in "".join(doc[0].get_text().split()):
                    raise ValueError("无法从样例封面提取中文，请检查字体和 PDF 导出接口。")
            return {"ok": True, "pages": version["count"],
                    **{key: pair[key] for key in ("office", "office_warnings") if key in pair}}
    except Exception as exc:
        # Broken packages and failed converters must not hide the other routes.
        return {"ok": False, "error": str(exc), "next": {
            "docx": "检查 Python 依赖及 office_candidates。可用 --office 指定已安装的接口。",
            "latex": "检查 latexmk、XeLaTeX、BibTeX、ctex 和中文字体。保留源码及编译日志。",
            "typst": "检查 typst compile --help 的 --deps 支持及 typst fonts 字体清单。",
        }[fmt]}


def main() -> int:
    from office_export import OFFICES
    parser = argparse.ArgumentParser(description="Probe local capabilities for report output routes.")
    parser.add_argument("--verify", action="store_true", help="Export and render bundled samples in a temporary directory")
    parser.add_argument("--office", choices=OFFICES, default="auto", help="DOCX provider for --verify")
    parser.add_argument(
        "--format",
        action="append",
        dest="formats",
        default=None,
        choices=["docx", "latex", "typst"],
        help="Format route to probe: docx, latex, typst. Repeatable.",
    )
    parser.add_argument("--json", action="store_true", help="Print JSON only.")
    parser.add_argument(
        "--require",
        action="append",
        dest="require",
        choices=["docx", "latex", "typst"],
        default=[],
        help="Fail if any listed format route is unavailable.",
    )
    parser.add_argument("--strict", action="store_true", help="Equivalent to --require docx --require latex --require typst")
    parser.add_argument(
        "--summary",
        action="store_true",
        help="Print concise one-line summary after JSON or text output.",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="Optional path to write JSON report.",
    )
    args = parser.parse_args()

    required = set(args.require)
    if args.strict:
        required.update({"docx", "latex", "typst"})
    formats = sorted(set(args.formats or required or ["docx", "latex", "typst"]) | required)
    report = build_report(formats)
    if args.verify:
        for fmt, detail in report.routes.items():
            detail["verification"] = verify(fmt, args.office)
            detail["status"] = "sample export and render passed" if detail["verification"]["ok"] else "sample verification failed"

    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(report.to_json(), encoding="utf-8")

    if args.json:
        print(report.to_json())
    else:
        print(f"platform: {report.platform}")
        print(f"release: {report.release}")
        print(f"host: {report.host}")
        print(f"has_wsl: {report.has_wsl}")
        for fmt, detail in report.routes.items():
            print(f"{fmt}: {detail['status']} ({detail['available']})")
            if args.verify:
                print(json.dumps(detail["verification"], ensure_ascii=False))

    required = set(args.require)
    if args.strict:
        required.update({"docx", "latex", "typst"})

    missing = [fmt for fmt in sorted(required) if not report.routes.get(fmt, {}).get("available")]
    if args.summary:
        can_docx = report.routes.get("docx", {}).get("available", False)
        can_latex = report.routes.get("latex", {}).get("available", False)
        can_typst = report.routes.get("typst", {}).get("available", False)
        print(f"summary: docx={can_docx} latex={can_latex} typst={can_typst}", file=sys.stderr if args.json else sys.stdout)

    failed = args.verify and any(not r["verification"]["ok"] for r in report.routes.values())
    return 3 if missing or failed else 0


if __name__ == "__main__":
    from portable_tools import activate
    activate()
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
