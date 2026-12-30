"""Validate explicit report choices. Does not infer consent, fetch assets or build files."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

VISUAL_TEMPLATES = {".png", ".jpg", ".jpeg", ".webp", ".pdf"}


def questions(record: dict) -> dict[str, str]:
    if not isinstance(record, dict):
        raise ValueError("Expected a JSON object with explicit report choices")
    task = record.get("task", "create")
    if task not in ("create", "review", "revise", "polish", "layout", "comments", "convert"):
        raise ValueError("Unknown report task")
    if task == "review":
        return {}
    missing = {}
    new = task == "create"
    if not new and (not isinstance(record.get("scope"), str) or not record["scope"].strip()):
        missing["scope"] = "需要处理哪份现稿、哪些内容？"
    converting_docx = task == "convert" and record.get("format") == "docx"
    if converting_docx and record.get("template") not in ("provided", "builtin", "none"):
        missing["template"] = "转换为 Word 时请指定目标模板、内置版式或无封面。"
    elif (new or "template" in record) and record.get("template") not in ("provided", "builtin", "existing", "none"):
        missing["template"] = "有学校模板、格式要求或参考报告吗？可上传、发链接，或选用内置模板。"
    if record.get("format") not in ("docx", "latex", "typst"):
        missing["format"] = "源格式选 LaTeX、DOCX 还是 Typst？三种均交付可编辑原件和对应的 PDF。"
    if new and (not isinstance(record.get("style"), str) or not record["style"].strip()):
        missing["style"] = "希望怎样表述？正式学术、实验纪实、课程心得、沿用样稿或自定义？"
    logo = record.get("logo")
    if (new or "logo" in record) and (
        logo not in ("official", "provided", "preserve", "none")
        or (logo == "preserve" and record.get("template") not in ("provided", "existing")
            and (new or converting_docx or "template" in record))
    ):
        missing["logo"] = "封面沿用原样、使用自备校徽、按学校全称去官网查找，还是不加校徽？"
    if record.get("format") == "docx" and record.get("template") == "none" and logo in ("provided", "official"):
        missing["template"] = "插入校徽需要封面，请确认选用内置封面还是已有模板。"
    if logo == "official" and (not isinstance(record.get("school"), str) or not record["school"].strip()):
        missing["school"] = "学校全称是什么？如有分校或同名学校，请注明校区或官网。"
    if task in ("layout", "convert") and record.get("ai") is True:
        raise ValueError("Use a separate illustrated revision for new AI content")
    if not new and "ai" not in record:
        if {"count", "ppt", "vector", "vector_format"}.intersection(record):
            raise ValueError("Missing explicit AI illustration choice")
        return missing
    return {**missing, **illustration_questions(record)}


def illustration_questions(record):
    missing = {}
    if type(record.get("ai")) is not bool:
        missing["ai"] = "复杂形态或剖面需要内置生图吗？简单几何和流程图会直接绘制。"
    elif record["ai"]:
        count = record.get("count")
        if count != "auto" and (type(count) is not int or count < 1):
            missing["count"] = "最终插入几张 AI 示意图？可指定正整数，或明确让智能体按需决定。"
        if type(record.get("vector")) is not bool:
            missing["vector"] = "需要矢量图吗？需要时先生成，再高保真复现为可编辑 PPTX 并导出矢量图，也可指定其他矢量格式。不需要则直接插入位图。"
        if "ppt" in record:
            raise ValueError("旧字段 ppt 已停用，请依据原回答改用 vector。未明确矢量需求时先询问用户。")
        if "vector_format" in record and (
            record.get("vector") is not True or not isinstance(record["vector_format"], str)
            or record["vector_format"].strip().lower().lstrip(".") in
            {"", "png", "jpeg", "jpg", "webp", "gif", "bmp", "tiff", "tif"}
        ):
            raise ValueError("vector_format requires vector=true and a vector-capable format")
    elif {"count", "ppt", "vector", "vector_format"}.intersection(record):
        raise ValueError("Remove illustration count and format choices when AI illustrations are disabled")
    return missing


def check(path: Path, fmt: str | None = None) -> dict:
    answers = json.loads(path.read_text(encoding="utf-8-sig"))
    pending = questions(answers)
    if pending:
        raise ValueError("\n".join(f"{key}: {question}" for key, question in pending.items()))
    if fmt and answers.get("task") == "review":
        raise ValueError("A read-only review cannot build a report")
    if fmt and answers["format"] != fmt:
        raise ValueError("Requested format differs from the confirmed intake")
    return answers


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    try:
        check(parser.parse_args().record)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print("Report choices complete. Verify supplied materials separately.")
