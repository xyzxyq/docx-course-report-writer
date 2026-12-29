#!/usr/bin/env python3
"""Route report generation to DOCX, LaTeX PDF, or Typst PDF workflows."""

from __future__ import annotations

import argparse
import json
import re
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def _run(cmd: list[str], cwd: Path | None = None, timeout: int = 300, *, runner=None) -> str:
    try:
        proc = (runner or subprocess.run)(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                         text=True, encoding="utf-8", errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"Build timed out after {timeout}s: {cmd[0]}") from exc
    if proc.returncode:
        raise RuntimeError(f"Build failed ({proc.returncode}): {cmd[0]}\n{proc.stdout}\n{proc.stderr}")
    return proc.stdout + "\n" + proc.stderr


def _publish(candidate: Path, output: Path, force: bool) -> None:
    # Stage on the destination filesystem; failed builds never touch the old report.
    fd, name = tempfile.mkstemp(prefix=".report-", suffix=output.suffix, dir=output.parent)
    os.close(fd)
    staged = Path(name)
    try:
        shutil.copyfile(candidate, staged)
        if not force and output.exists():
            raise RuntimeError(f"Output already exists: {output}; use --force to replace")
        staged.replace(output)
    finally:
        staged.unlink(missing_ok=True)


def _generate_docx(args: argparse.Namespace) -> None:
    cmd = [
        sys.executable,
        str(Path(__file__).resolve().parent / "build_report.py"),
        "--draft", str(args.draft),
        "--output", str(args.output),
    ]
    if args.refs:
        cmd.extend(["--refs", str(args.refs)])
    if args.template:
        cmd.extend(["--template", str(args.template)])
    if args.sample_start is not None:
        cmd.extend(["--sample-start", args.sample_start])
    if args.no_default_template:
        cmd.append("--no-default-template")
    if args.no_toc:
        cmd.append("--no-toc")
    if args.drop_template_body:
        cmd.append("--drop-template-body")
    if args.title:
        cmd.extend(["--title", args.title])
    if args.table_style:
        cmd.extend(["--table-style", args.table_style])
    if args.school_logo:
        cmd.extend(["--school-logo", str(args.school_logo)])
    if args.course:
        cmd.extend(["--course", args.course])
    if args.college:
        cmd.extend(["--college", args.college])
    if args.major:
        cmd.extend(["--major", args.major])
    if args.student_name:
        cmd.extend(["--student-name", args.student_name])
    if args.student_id:
        cmd.extend(["--student-id", args.student_id])
    if args.teacher:
        cmd.extend(["--teacher", args.teacher])
    if args.date:
        cmd.extend(["--date", args.date])
    if args.root:
        cmd.extend(["--root", str(args.root)])
    if args.no_number_headings:
        cmd.append("--no-heading-numbering")
    if args.no_figure_numbering:
        cmd.append("--no-figure-numbering")
    if args.include_image_source_lines:
        cmd.append("--include-image-source-lines")

    _run(cmd, timeout=args.timeout)


def build_docx(args: argparse.Namespace) -> None:
    with tempfile.TemporaryDirectory(prefix="report-build-") as tmp:
        candidate = Path(tmp) / args.output.name
        staged_args = argparse.Namespace(**vars(args))
        staged_args.output = candidate
        _generate_docx(staged_args)
        if not candidate.is_file():
            raise RuntimeError("DOCX builder did not produce an artifact")
        _publish(candidate, args.output, args.force)
    print(f"DOCX generated (fields/layout not finalized): {args.output}")


def _compile(args, executable, project, work, artifacts):
    artifacts.mkdir()
    if args.format == "typst":
        candidate = artifacts / "report.pdf"
        deps = artifacts / "inputs.json"
        cmd = [executable, "compile", "--root", str(project), "--deps", str(deps),
               str(work), str(candidate)]
    else:
        candidate = artifacts / (work.stem + ".pdf")
        flag = {"xelatex": "-xelatex", "lualatex": "-lualatex", "pdflatex": "-pdf"}[args.latex_engine]
        cmd = [executable, "-norc", flag, "-recorder", "-no-shell-escape", "-g",
               "-interaction=nonstopmode", "-halt-on-error", "-file-line-error",
               "-outdir=" + str(artifacts), "./" + work.name]
    log = _run(cmd, cwd=work.parent, timeout=args.timeout, runner=getattr(args, "runner", None))
    if not candidate.is_file() or candidate.stat().st_size < 8:
        raise RuntimeError("Compiler produced no fresh PDF")
    with candidate.open("rb") as pdf:
        if pdf.read(5) != b"%PDF-":
            raise RuntimeError("Compiler output is not a PDF")
    if args.format == "typst":
        names = json.loads(deps.read_text(encoding="utf-8"))["inputs"]
    else:
        # BibTeX reads the bibliography outside the TeX engine's .fls recorder.
        fls = (artifacts / (work.stem + ".fls")).read_text(encoding="utf-8")
        fdb = (artifacts / (work.stem + ".fdb_latexmk")).read_text(encoding="utf-8")
        names = re.findall(r"^INPUT (.+)$", fls, re.M)
        names.extend(re.findall(r'^  "([^"]+\.(?:bib|bst))" ', fdb, re.M))
    inputs = set()
    original = (args.project_root or args.source.parent).resolve()
    intake = args.intake.resolve() if args.intake else None
    for name in set(names):
        path = (work.parent / name).resolve()
        if path.is_relative_to(original) or path == intake:
            raise RuntimeError(f"Compiler read the original workspace: {path}. Use relative project paths.")
        if path.is_relative_to(project) and path.is_file():
            inputs.add(path.relative_to(project))
    if work.relative_to(project) not in inputs:
        raise RuntimeError("Compiler did not record the report source")
    return candidate, inputs, log


def build_native(args: argparse.Namespace, *, preview=False) -> Path | None:
    source = args.source.resolve()
    root = (args.project_root or source.parent).resolve()
    if not root.is_dir() or not source.is_relative_to(root):
        raise RuntimeError("--source must be inside --project-root")
    engine = "typst" if args.format == "typst" else "latexmk"
    executable = shutil.which(engine)
    if not executable:
        raise RuntimeError(f"Required command not found: {engine}")
    if args.format == "latex" and not shutil.which(args.latex_engine):
        raise RuntimeError(f"Required LaTeX engine not found: {args.latex_engine}")

    output = args.output
    # Copy to a fresh workspace, never to a user-owned source-named directory.
    with tempfile.TemporaryDirectory(prefix="report-build-") as tmp:
        staging = Path(tmp).resolve()
        if staging.is_relative_to(root):
            raise RuntimeError("Project root includes the temporary workspace; select a narrower project root")
        project = staging / "project"
        intake = args.intake.resolve() if args.intake else None

        def ignore(directory, names):
            directory = Path(directory)
            excluded = []
            for name in names:
                path = directory / name
                if (name.startswith((".", "~$")) or name in {"__pycache__", "Thumbs.db"}
                        or path == intake or path.suffix.lower() in {".pem", ".key", ".p12", ".pfx"}
                        or path == output or name.startswith(output.stem + "-sources-")
                        or (output.parent != root and output.parent.is_relative_to(root)
                            and path == output.parent)):
                    excluded.append(name)
                elif path.is_symlink():
                    raise RuntimeError(f"Symlink in project: {path}; use a self-contained source project")
            return excluded

        shutil.copytree(root, project, ignore=ignore)
        work = project / source.relative_to(root)
        if not work.is_file():
            raise RuntimeError("Output directory contains the source; choose a separate output directory")
        candidate, inputs, _ = _compile(args, executable, project, work, staging / "first")
        if preview:
            # The second clean build and dependency bundle are mandatory for published versions only.
            _publish(candidate, output, args.force)
            return None
        clean = staging / "clean"
        for rel in sorted(inputs):
            target = clean / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(root / rel, target)
        # Publish only the PDF rebuilt from exactly the selected source files.
        rebuild = staging / "rebuild"
        shutil.copytree(clean, rebuild)
        candidate, used, build_log = _compile(
            args, executable, rebuild, rebuild / source.relative_to(root), staging / "second")
        if inputs != used:
            raise RuntimeError("Input dependencies changed in clean rebuild")
        bundle = Path(tempfile.mkdtemp(prefix=output.stem + "-sources-", dir=output.parent))
        try:
            shutil.copytree(clean, bundle, dirs_exist_ok=True)
            log_path = bundle.with_name(bundle.name + ".log")
            log_path.write_text(build_log or "", encoding="utf-8")
            _publish(candidate, output, args.force)
        except Exception:
            # Only this invocation's newly created bundle is safe to remove.
            shutil.rmtree(bundle)
            bundle.with_name(bundle.name + ".log").unlink(missing_ok=True)
            raise
    print(f"Source snapshot: {bundle / source.relative_to(root)}")
    print(f"PDF generated (content/layout review still required): {output}")
    return bundle


def main() -> None:
    parser = argparse.ArgumentParser(description="Route report output by requested format.")
    parser.add_argument("--format", choices=["docx", "latex", "typst"], required=True)
    parser.add_argument("--intake", type=Path, help="Validate the report choice record before building")
    parser.add_argument("--draft", type=Path, help="Markdown draft for DOCX route")
    parser.add_argument("--refs", type=Path, help="Reference list for DOCX route")
    parser.add_argument("--output", type=Path, required=True, help="Primary output path")
    parser.add_argument("--source", type=Path, help="LaTeX (.tex) or Typst (.typ) source for non-DOCX routes")
    parser.add_argument("--template", type=Path)
    parser.add_argument("--no-default-template", action="store_true")
    parser.add_argument("--no-toc", action="store_true")
    parser.add_argument("--drop-template-body", action="store_true")
    parser.add_argument("--sample-start", help="Exact first paragraph of the replaceable DOCX sample suffix")
    parser.add_argument("--title", default="")
    parser.add_argument("--table-style", choices=("three-line", "grid"), help="DOCX data table rules")
    parser.add_argument("--school-logo", type=Path, help="Verified local PNG/JPEG for built-in DOCX cover")
    parser.add_argument("--course", default="")
    parser.add_argument("--college", default="")
    parser.add_argument("--major", default="")
    parser.add_argument("--student-name", default="")
    parser.add_argument("--student-id", default="")
    parser.add_argument("--teacher", default="")
    parser.add_argument("--date", default="")
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--include-image-source-lines", action="store_true")
    parser.add_argument("--no-heading-numbering", dest="no_number_headings", action="store_true")
    parser.add_argument("--no-figure-numbering", dest="no_figure_numbering", action="store_true")
    parser.add_argument("--project-root", type=Path, help="Native project root; defaults to source parent")
    parser.add_argument("--latex-engine", choices=["xelatex", "lualatex", "pdflatex"], default="xelatex")
    parser.add_argument("--timeout", type=int, default=300, help="Build timeout in seconds")
    parser.add_argument("--force", action="store_true", help="Replace an existing output file only after a successful build")
    args = parser.parse_args()

    if args.intake:
        from report_intake import check
        try:
            choices = check(args.intake, args.format)
        except (OSError, ValueError) as exc:
            parser.error(str(exc))
        if args.format == "docx":
            if choices.get("task", "create") not in ("create", "convert") or choices.get("template") == "existing":
                parser.error("Use revise_docx.py for scoped edits. Do not rebuild an existing report as a template.")
            for key in ("title", "course", "college", "major", "teacher", "date", "student_name", "student_id"):
                value = choices.get(key, "")
                if not isinstance(value, str) or "\x00" in value:
                    parser.error(f"Invalid cover field: {key}")
                if not getattr(args, key):
                    setattr(args, key, value.strip())
            if choices.get("identity") == "placeholder" and (args.student_name or args.student_id):
                parser.error("The confirmed cover reserves blank name and student ID fields")
            if choices["template"] == "provided" and not args.template:
                parser.error("Pass a copy of the supplied DOCX with --template or edit the source directly")
            if choices["template"] in ("none", "builtin") and args.template:
                parser.error("The supplied DOCX differs from the confirmed template choice")
            if choices["template"] == "none":
                args.no_default_template = True
            if choices["template"] == "builtin" and args.no_default_template:
                parser.error("Cannot skip the confirmed built-in template")
            if choices.get("logo") in ("official", "provided") and not args.template and not args.school_logo:
                parser.error("Missing verified --school-logo for the built-in DOCX cover")
            if choices.get("logo", "none") in ("preserve", "none") and args.school_logo:
                parser.error("The intake did not request a new school logo")

    expected_suffix = ".docx" if args.format == "docx" else ".pdf"
    if args.output.suffix.lower() != expected_suffix:
        parser.error(f"--output must end in {expected_suffix}; the path is never silently rewritten")
    if args.sample_start is not None and (args.format != "docx" or not args.template):
        parser.error("--sample-start requires --format docx and --template")
    if args.table_style and args.format != "docx":
        parser.error("--table-style applies to DOCX only")
    if args.school_logo and (args.format != "docx" or not args.school_logo.is_file()
                             or args.school_logo.suffix.lower() not in {".png", ".jpg", ".jpeg"}):
        parser.error("--school-logo requires a local PNG/JPEG and --format docx")
    if args.timeout <= 0:
        parser.error("--timeout must be positive")
    # Reject symlinks before resolve(), which would hide the destination identity.
    if args.output.is_symlink():
        parser.error("--output must not be a symlink")
    args.output = args.output.resolve()
    if args.output.exists() and (not args.output.is_file() or not args.force):
        parser.error("Output exists; --force permits replacing a file, never a directory")
    if args.format == "docx":
        if not args.draft or not args.draft.is_file() or (args.refs and not args.refs.is_file()):
            parser.error("DOCX requires an existing --draft and, if supplied, an existing --refs file")
        if args.output in {args.draft.resolve(), args.refs.resolve() if args.refs else None,
                           (args.template or Path(__file__).resolve().parent.parent / "skill-assets/default-course-report-template.docx").resolve()}:
            parser.error("Output must not overwrite an input or template")
    elif not args.source or not args.source.is_file() or args.source.suffix.lower() != {"latex": ".tex", "typst": ".typ"}[args.format]:
        parser.error("Native route requires an existing --source with the selected format's extension")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    try:
        if args.format == "docx":
            build_docx(args)
        else:
            build_native(args)
    except (OSError, RuntimeError, ValueError, KeyError) as exc:
        raise SystemExit(str(exc)) from exc


if __name__ == "__main__":
    main()
