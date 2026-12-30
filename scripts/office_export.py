"""Discover local DOCX exporters without launching Office. Test only on disposable copies."""
from __future__ import annotations

import os
import re
from pathlib import Path
import shutil
import subprocess
import tempfile
from zipfile import BadZipFile, ZipFile

from check_environment import find_soffice

OFFICES = ("auto", "libreoffice", "word", "wps")


def server_provider(command):
    # A per-user WPS association can shadow Microsoft's machine-wide CLSID.
    match = re.search(r'(?:^|[\\/"])(winword|wps|kwps)\.exe(?=["\s]|$)', command, re.I)
    if match:
        return "word" if match.group(1).lower() == "winword" else "wps"
    return None


def registered_providers():
    if os.name != "nt":
        return
    import winreg
    seen = set()
    for name, progid in (("word", "Word.Application"), ("wps", "KWPS.Application"), ("wps", "WPS.Application")):
        for view in (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY):
            try:
                with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, progid + r"\CLSID", 0, winreg.KEY_READ | view) as key:
                    clsid = winreg.QueryValueEx(key, "")[0]
                server = rf"CLSID\{clsid}\LocalServer32"
                with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, server, 0, winreg.KEY_READ | view) as key:
                    actual = server_provider(winreg.QueryValueEx(key, "")[0])
                # Only use an interface for its own product. Do not try a
                # shadowed Word.Application as a substitute for KWPS.Application.
                if clsid not in seen and (not actual or actual == name):
                    seen.add(clsid)
                    yield name, progid
                break
            except OSError:
                continue


def exporters():
    office = find_soffice()
    if office:
        yield "libreoffice", office, None
    shell = shutil.which("pwsh.exe") or shutil.which("powershell.exe")
    if shell:
        for name, progid in registered_providers():
            yield name, shell, progid


def _convert(source, folder, provider, builtin, runner):
    name, executable, progid = provider
    editable = folder / source.name
    pdf = editable.with_suffix(".pdf")
    if name == "libreoffice":
        from preview_docx import export_pdf, preview
        if builtin:
            preview(source, folder, executable, runner=runner)
        else:
            folder.mkdir()
            shutil.copyfile(source, editable)
            profile = "-env:UserInstallation=" + (folder.parent / "profile").as_uri()
            export_pdf(editable, folder, profile, executable, runner=runner)
    else:
        folder.mkdir()
        # Avoid passing original names, long paths or user documents to COM.
        staging = folder.parent / "report.docx"
        shutil.copyfile(source, staging)
        script = Path(__file__).with_name("update_word_fields.ps1").resolve()
        cmd = [executable, "-NoProfile", "-NonInteractive", "-STA", "-File", str(script),
               "-ProgId", progid, "-DocxPath", str(staging), "-ExportPdf"]
        if not builtin:
            cmd.append("-ReadOnlyExport")
        proc = (runner or subprocess.run)(cmd, timeout=150, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                         stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace",
                                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if proc.returncode:
            raise RuntimeError(f"{progid} 导出失败，请检查激活、COM 与 PowerShell 权限。{proc.stdout[-500:]}")
        shutil.copyfile(staging if builtin else source, editable)
        shutil.copyfile(staging.with_suffix(".pdf"), pdf)
    return editable, pdf


def validate_pair(editable, pdf, builtin):
    import pymupdf
    with ZipFile(editable) as archive:
        main = archive.read("word/document.xml")
        if archive.testzip():
            raise ValueError("导出后的 DOCX 已损坏")
    with pymupdf.open(pdf) as doc:
        if not doc.is_pdf or doc.needs_pass or not doc.page_count:
            raise ValueError("未生成可阅读的 PDF")
        if builtin:
            if doc.page_count < 3 or b"TOC " not in main:
                raise ValueError("未保留内置目录或正文分页")
            toc = "".join(doc[1].get_text().split())
            if not toc or "目录将在Word中更新" in toc or "错误!" in toc or "Error!" in toc:
                raise ValueError("导出后的目录未正确更新")


def word_pair(source, work, runner=None, *, office="auto", preferred=None):
    from xml.etree import ElementTree

    try:
        with ZipFile(source) as archive:
            main = archive.read("word/document.xml")
            ElementTree.fromstring(main)
    except (BadZipFile, KeyError, RuntimeError, ElementTree.ParseError) as exc:
        raise ValueError("无法打开 Word 稿，请检查 DOCX 文件是否完整、未加密。") from exc
    builtin = b"ReportCoverMetadata" in main and (
        "目录将在 Word 中更新。".encode() in main or b"PAGEREF ReportHeading" in main)
    providers = [p for p in exporters() if office in ("auto", p[0])]
    if preferred:
        providers.sort(key=lambda p: p[0] != preferred)
    if not providers:
        if office == "word":
            raise ValueError("未找到可用的 Microsoft Word COM。请检查 Word.Application 是否被 WPS 接管，"
                             "以及 Word 是否已注册。未切换应用。")
        raise ValueError(f"没有可用的 DOCX 导出接口 ({office})。请检查 LibreOffice 或 Windows Word/WPS "
                         "文字的 COM 注册和 PowerShell。运行 check_environment.py --format docx --verify。")
    try:
        import pymupdf
    except ImportError as exc:
        raise ValueError("验证 PDF 需要 PyMuPDF。请在当前解释器运行 python -m pip install PyMuPDF。") from exc
    warnings = []
    for provider in providers:
        name = provider[0]
        # A hung desktop app may keep its own staging file locked. Only copy
        # verified results back to the session's temporary workspace.
        with tempfile.TemporaryDirectory(prefix="duedone-office-", ignore_cleanup_errors=True) as temp:
            try:
                editable, pdf = _convert(source, Path(temp).resolve() / "word", provider, builtin, runner)
                validate_pair(editable, pdf, builtin)
            except InterruptedError:
                raise
            except subprocess.TimeoutExpired:
                warnings.append(f"{name} 转换超时，请检查后台弹窗、打印机或加载项")
                continue
            except (OSError, ValueError, RuntimeError, ImportError, BadZipFile, KeyError, subprocess.SubprocessError) as exc:
                warnings.append(f"{name}: {str(exc)[:600]}")
                continue
            if preferred and preferred != name:
                warnings.append(f"导出工具从 {preferred} 切换为 {name}，请重新核对分页和目录。")
            target = work / "word"
            target.mkdir()
            shutil.copyfile(editable, target / editable.name)
            shutil.copyfile(pdf, target / pdf.name)
            return target / editable.name, target / pdf.name, {"office": name, "office_warnings": warnings}
    raise RuntimeError("DOCX 导出未完成，保留原稿。" + " | ".join(warnings))
