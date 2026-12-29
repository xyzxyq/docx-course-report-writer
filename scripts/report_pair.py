"""Export once from the editable report. Deliver exactly the PDF that was reviewed."""
from __future__ import annotations

import argparse
import contextlib
import io
from pathlib import Path
import shutil
import tempfile
from zipfile import BadZipFile, ZipFile

from check_environment import find_soffice
from report_intake import check as check_intake
from review_pages import digest, snapshot
from route_report_output import build_native

FORMATS = {".docx": "docx", ".tex": "latex", ".typ": "typst"}


def word_pair(source, work, runner=None):
    from preview_docx import export_pdf, preview

    soffice = find_soffice()
    if not soffice:
        raise ValueError("DOCX 预览需要 LibreOffice，请安装后将 soffice 加入 PATH。")
    try:
        with ZipFile(source) as archive:
            main = archive.read("word/document.xml")
    except (BadZipFile, KeyError) as exc:
        raise ValueError("无法打开 Word 稿，请检查 DOCX 文件是否完整、未加密。") from exc
    folder = work / "word"
    editable = folder / source.name
    if b"ReportCoverMetadata" in main and (
            "目录将在 Word 中更新。".encode() in main or b"PAGEREF ReportHeading" in main):
        preview(source, folder, soffice, runner=runner)
        return editable, editable.with_suffix(".pdf")
    folder.mkdir()
    shutil.copyfile(source, editable)
    pdf = export_pdf(editable, folder, "-env:UserInstallation=" + (work / "profile").as_uri(), soffice, runner=runner)
    return editable, pdf


def prepare(session: Path, args):
    source = args.source.expanduser().resolve()
    fmt = FORMATS.get(source.suffix.lower())
    if not fmt or not source.is_file():
        raise ValueError("请提供可编辑的 .docx、.tex 或 .typ 源文件，PDF 由源文件导出。")
    if args.intake:
        check_intake(args.intake, fmt)
    original_sha = digest(source)
    preview = args.command == "progress"
    runner = getattr(args, "runner", None)
    with tempfile.TemporaryDirectory(prefix="duedone-export-") as temp:
        work = Path(temp).resolve()
        log = None
        if fmt == "docx":
            editable, pdf = word_pair(source, work, runner)
        else:
            project = (args.project_root or source.parent).expanduser().resolve()
            if session.is_relative_to(project):
                raise ValueError("请将审阅会话目录放在源码项目外，避免误收录工作文件。")
            pdf = work / (source.stem + ".pdf")
            options = argparse.Namespace(format=fmt, source=source, project_root=project,
                                         output=pdf, intake=args.intake, latex_engine=args.latex_engine,
                                         timeout=300, force=False, runner=runner)
            with contextlib.redirect_stdout(io.StringIO()):
                bundle = build_native(options, preview=preview)
            if not preview:
                log = bundle.with_name(bundle.name + ".log")
                if digest(bundle / source.relative_to(project)) != original_sha:
                    raise ValueError("构建期间入口文件发生变化，请重新导出。")
                editable = Path(shutil.make_archive(str(work / (source.stem + "-sources")), "zip", bundle))
        if digest(source) != original_sha:
            raise ValueError("构建期间源文件发生变化，请重新导出。")
        if preview:
            return snapshot(session, pdf, None)
        version = snapshot(session, pdf, source, render=args.command != "export")
        folder = session / version["dir"]
        try:
            if version["source_sha"] != original_sha:
                raise ValueError("生成预览期间源文件发生变化，请重新导出。")
            private_copy = folder / editable.name
            shutil.copyfile(editable, private_copy)
            if log:
                shutil.copyfile(log, folder / "build.log")
            version.update(format=fmt, editable=editable.name, editable_sha=digest(private_copy),
                           pdf=pdf.name)
        except Exception:
            shutil.rmtree(folder, ignore_errors=True)
            raise
        return version


class DeliveryError(ValueError):
    """Delivery failures that can be shown without disclosing local paths."""


def deliver(root: Path, version: dict, destination: Path):
    """A fresh directory prevents mixed-version pairs and silent replacement."""
    target = destination.expanduser().absolute()
    folder = root / version["dir"]
    files = [(folder / version["editable"], target / version["editable"], version["editable_sha"]),
             (folder / "report.pdf", target / version["pdf"], version["sha"])]
    if target.is_symlink():
        raise DeliveryError("交付目录不能是符号链接。请更换目录后重试。")
    if target.exists():
        if (not target.is_dir() or any(out.is_symlink() or not out.is_file() or digest(out) != sha
                                       for _, out, sha in files)):
            raise DeliveryError("交付目录已被占用，未覆盖任何文件。请先重命名该目录再重试。")
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        temp = Path(tempfile.mkdtemp(prefix=".duedone-", dir=target.parent))
        try:
            for source, out, sha in files:
                path = temp / out.name
                shutil.copyfile(source, path)
                if digest(path) != sha:
                    raise DeliveryError("文件和审阅版不一致，已停止交付。请让 Agent 核对文件后重试。")
            if target.exists():
                raise FileExistsError(target)
            temp.rename(target)
        finally:
            if temp.exists():
                shutil.rmtree(temp)
    return {"format": version["format"], "editable": str(files[0][1]), "pdf": str(files[1][1]),
            "pdf_sha": version["sha"], "pages": version["count"]}
