"""Collect report requirements locally. The browser never receives filesystem access."""
from __future__ import annotations

import json
from pathlib import Path
import secrets
import shutil

from report_intake import VISUAL_TEMPLATES, questions
from report_layout import layout_rules
from review_session import check, require, string

MIB = 1024 * 1024
MAX_FILE = 32 * MIB
EXTENSIONS = {
    "template": ".docx .dotx .tex .typ .zip .odt .doc " + " ".join(VISUAL_TEMPLATES),
    "logo": ".jpg .jpeg .png .svg .pdf .webp",
    "reference": (".docx .doc .odt .pdf .tex .typ .bib .md .txt .csv .tsv .xlsx .xls .pptx .ppt "
                  ".json .log .zip .png .jpg .jpeg .webp .svg .mmd .drawio .py .ipynb .r"),
}
TEXT = {"title": 260, "requirements": 12000, "length": 120, "style": 260, "school": 160, "course": 160,
        "college": 120, "major": 120, "student_name": 100, "student_id": 100, "teacher": 100, "date": 80,
        "vector_format": 80, "layout": 1200}
CHOICES = {"format": ("docx", "latex", "typst"), "template": ("builtin", "provided", "none", "existing"),
           "logo": ("none", "preserve", "official", "provided"), "identity": ("fill", "placeholder"),
           "diagram": ("auto", "tikz", "mermaid", "none")}


def material(setup, role, name, size, *, linked=False):
    require(isinstance(role, str) and role in EXTENSIONS and isinstance(name, str)
            and 0 < len(name.encode("utf-8")) <= 220 and not name.startswith(".")
            and not any(c in name for c in "/\\:") and name.isprintable()
            and Path(name).suffix.lower() in EXTENSIONS[role].split(), "请检查文件名和文件类型。")
    items = setup["materials"]
    require(len(items) < 24 and size > 0, "请选择非空文件，每次最多添加 24 份材料。")
    if not linked:
        total = sum(m["size"] for m in items if not m["linked"])
        require(size <= MAX_FILE and size + total <= 128 * MIB, "单份文件限 32 MB，总计限 128 MB。")
    return {"id": secrets.token_hex(12), "name": name, "role": role, "size": size, "linked": linked}


def project_file(project, value, root):
    require(project, "本次没有指定项目目录，请改用上传。")
    path = Path(string(value, 2048))
    base = Path(project)
    if path.is_absolute() and path.is_relative_to(base):
        path = path.relative_to(base)
    require(not any(part.startswith(".") for part in path.parts), "请指定项目内的非隐藏文件。")
    target = (base / path).resolve()
    require(target.is_relative_to(base) and not target.is_relative_to(root)
            and not any(part.startswith(".") for part in target.relative_to(base).parts)
            and target.is_file(), "未找到项目内的这份文件，请检查路径。")
    return target


def link(setup, role, path, root):
    target = project_file(setup["project"], path, root)
    item = material(setup, role, target.name, target.stat().st_size, linked=True)
    require(not any(m["path"] == str(target) and m["role"] == role for m in setup["materials"]),
            "这份文件已添加。")
    setup["materials"].append({**item, "path": str(target)})


def new_setup(root, project, prefill):
    form = json.loads(prefill.read_text(encoding="utf-8-sig")) if prefill else {}
    require(isinstance(form, dict) and form.pop("task", "create") == "create", "写作设置用于新建报告。")
    project = project.expanduser().resolve() if project else None
    require(not project or project.is_dir() and project.parent != project, "请指定具体的工作目录。")
    setup = {"project": str(project) if project else None, "form": form, "materials": [],
             "recommendation": string(form.pop("recommendation", ""), 500, True)}
    items = form.pop("materials", [])
    require(isinstance(items, list))
    for item in items:
        require(isinstance(item, dict))
        link(setup, item.get("role"), item.get("path"), root)
    roles = {item["role"] for item in setup["materials"]}
    if "template" in roles:
        form.setdefault("template", "provided")
    if "logo" in roles:
        form.setdefault("logo", "provided")
    if form.get("identity") == "placeholder":
        form.pop("student_name", None)
        form.pop("student_id", None)
    validate_fields(form)
    return setup


def validate_fields(form):
    require(isinstance(form, dict) and form.keys() <= TEXT.keys() | CHOICES.keys() | {"ai", "count", "vector"},
            "写作要求中有不支持的字段。")
    for key in TEXT.keys() & form.keys():
        string(form[key], TEXT[key], True)
        require("\x00" not in form[key])
    for key in CHOICES.keys() & form.keys():
        require(form[key] in CHOICES[key], "请检查设置中的选项。")
    for key in ("ai", "vector"):
        require(key not in form or type(form[key]) is bool)
    count = form.get("count", "auto")
    require(count == "auto" or type(count) is int and count > 0, "请填写正整数或选择按需安排。")


def submit(setup, form, root):
    validate_fields(form)
    pending = questions(form)
    require(not pending, " ".join(pending.values()))
    items = []
    for role, key in (("template", "template"), ("logo", "logo")):
        if form[key] in ("provided", "existing"):
            require(sum(m["role"] == role for m in setup["materials"]) == 1,
                    "请指定一份模板或现稿。" if role == "template" else "请指定一份校徽文件。")
    for item in setup["materials"]:
        if item["role"] != "reference" and form[item["role"]] not in ("provided", "existing"):
            continue
        path = Path(item["path"])
        if item["role"] == "template" and form["template"] == "existing":
            require(path.suffix.lower() not in VISUAL_TEMPLATES - {".pdf"},
                    "图片是排版参考。请选择使用学校或自备模板，或添加可编辑现稿。")
        if item["linked"]:
            require(project_file(setup["project"], str(path), root) == path, "项目文件位置已变化。")
        require(path.is_file() and path.stat().st_size == item["size"], "材料已变化，请重新添加。")
        items.append({k: item[k] for k in ("role", "name", "path", "linked")})
    require(form.get("title", "").strip() or form.get("requirements", "").strip()
            or any(m["role"] != "logo" for m in items), "请填写报告主题、写作要求或提供材料。")
    require(form.get("identity") in ("placeholder", "fill"), "请选择填写封面信息或先占位。")
    if form["identity"] == "placeholder":
        require(not form.get("student_name") and not form.get("student_id"), "占位模式不提交姓名与学号。")
    require(form["template"] != "none" or form["logo"] == "none", "无封面时无需校徽。")
    setup.update(form=form, record={"task": "create", **form, "materials": items})
    rules = layout_rules(form.get("requirements", ""), form.get("layout", ""))
    if rules:
        setup["record"]["typesetting"] = rules


def setup_update(root, state, action, body, content=None):
    if action == "guidance":
        check(state["status"] == "drafting", "写作阶段已结束，请在 PDF 上批注。")
        setup = state["setup"]
        notes = setup.get("guidance", [])
        check(isinstance(body, dict) and type(body.get("revision")) is int and type(body.get("after")) is int
              and body.get("revision") == state["revision"]
              and body.get("after") == len(notes), "写作意见已更新，请核对后重试。")
        require(len(notes) < 100, "本次写作意见已满，请在对话中补充。")
        notes.append(string(body.get("message"), 2000).strip())
        setup["guidance"] = notes
        return
    check(state["status"] == "setup", "写作要求已提交。")
    setup = state["setup"]
    check(isinstance(body, dict) and type(body.get("revision")) is int and body["revision"] == state["revision"],
          "写作设置已在其他标签页更新，请刷新后再操作。")
    if action == "intake":
        submit(setup, body.get("form"), root)
        state.update(status="intake_queued", title=setup["form"].get("title") or "新报告", message="")
    elif action == "link":
        link(setup, body.get("role"), body.get("path"), root)
    elif action == "upload":
        item = material(setup, body["role"], body["name"], len(content))
        folder = root / "materials" / item["id"]
        folder.mkdir(mode=0o700, parents=True)
        target = folder / item["name"]
        try:
            with target.open("xb") as output:
                output.write(content)
        except OSError:
            shutil.rmtree(folder, ignore_errors=True)
            raise
        setup["materials"].append({**item, "path": str(target)})
    elif action == "remove":
        items = setup["materials"]
        item = next((m for m in items if m["id"] == body.get("id")), None)
        require(item, "未找到这份材料。")
        if not item["linked"]:
            Path(item["path"]).unlink(missing_ok=True)
        items.remove(item)
    else:
        raise ValueError("未知操作")
    state["revision"] += 1
