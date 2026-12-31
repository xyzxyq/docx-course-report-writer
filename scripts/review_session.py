"""A review survives tool timeouts. Only the browser submits; only the agent publishes."""
from __future__ import annotations

from contextlib import contextmanager
import json
from pathlib import Path
import re
import sqlite3
import time

from review_pages import manifest


class Conflict(ValueError):
    """An obsolete tab, previous batch or stale candidate tried to write."""


def require(condition, message="请求参数无效"):
    if not condition:
        raise ValueError(message)


def check(condition, message="审阅状态已更新，请刷新后再试"):
    if not condition:
        raise Conflict(message)


def empty():
    return {"notes": [], "edit": None, "quick": None}


def pack(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def initialize(root, title, version, output, interactive, setup=None):
    data = {"seq": 1, "version": 1, "title": title, "output": str(output), "versions": [version], "revision": 0,
            "status": "reviewing", "draft": empty(), "batches": [], "active": None,
            "message": "", "server": None, "interactive": interactive}
    if setup is not None:
        data.update(version=0, versions=[], status="setup", setup=setup)
    with database(root, create=True) as db:
        db.execute("CREATE TABLE review (id INTEGER PRIMARY KEY, state TEXT NOT NULL)")
        db.execute("INSERT INTO review VALUES (1, ?)", (pack(data),))


@contextmanager
def database(root, create=False):
    path = root / "review.sqlite3"
    if not create and not path.is_file():
        raise ValueError("未找到审阅会话。请检查 --session 路径。")
    db = sqlite3.connect(path, timeout=8)
    try:
        with db:
            yield db
    finally:
        db.close()


def read(root):
    with database(root) as db:
        return json.loads(db.execute("SELECT state FROM review WHERE id=1").fetchone()[0])


def state_after(root, seq, seconds=15):
    # PRAGMA data_version does not reread the full document on each idle poll.
    with database(root) as db:
        def tick():
            return db.execute("PRAGMA data_version").fetchone()[0]
        start = tick()
        state = read(root)
        if state["seq"] != seq or state["status"] == "finished":
            return state
        end = time.monotonic() + seconds
        while (remaining := end - time.monotonic()) > 0:
            time.sleep(min(.1 if state["status"] in ("working", "queued", "decided") else .25, remaining))
            if tick() != start:
                return read(root)
    return None


@contextmanager
def transaction(root):
    with database(root) as db:
        db.execute("BEGIN IMMEDIATE")
        before = db.execute("SELECT state FROM review WHERE id=1").fetchone()[0]
        data = json.loads(before)
        yield data
        if pack(data) != before:
            data["seq"] += 1
            db.execute("UPDATE review SET state=? WHERE id=1", (pack(data),))


def for_browser(data):
    # The ticket, original filenames and all absolute paths stay on the CLI side.
    private = ("server", "versions", "output", "setup", "interactive", "tracking", "live")
    public = {key: value for key, value in data.items() if key not in private}
    if data["status"] in ("working", "drafting") and data.get("live"):
        public["live"] = {k: data["live"][k] for k in ("phase", "id", "page", "box") if k in data["live"]}
    public["protocol"] = 2
    if data["version"]:
        public["format"] = data["versions"][-1]["format"]
    else:
        setup = data["setup"]
        if data["status"] != "setup":
            public.update(typesetting=setup["record"].get("typesetting", {}),
                          guidance=setup.get("guidance", []), acknowledged=setup.get("acknowledged", 0))
        public.update(canLink=bool(setup["project"]), recommendation=setup["recommendation"],
                      form=setup["form"], materials=[{k: m[k] for k in ("id", "name", "role", "size", "linked")}
                                                   for m in setup["materials"]])
    return public


def string(value, limit=4000, optional=False):
    require(isinstance(value, str) and len(value) <= limit and (optional or value.strip()), "文本为空或过长")
    return value


def identifier(value):
    require(re.fullmatch(r"[\w-]{1,80}", string(value, 80), re.ASCII), "编号无效")
    return value


def coords(value, size):
    require(isinstance(value, list) and len(value) == size and
            all(type(x) in (int, float) and 0 <= x <= 1.00001 for x in value), "位置超出页面")
    if size == 4:
        require(value[0] + value[2] <= 1.00002 and value[1] + value[3] <= 1.00002, "选框超出页面")


def validate_note(note, state, partial=False):
    require(isinstance(note, dict) and note.keys() <= {
        "id", "kind", "page", "ver", "body", "section", "quote", "key", "scope", "rects", "path",
        "offsetBefore", "offsetAfter", "area", "place", "vector", "method", "caption", "count", "requiresApproval", "afterPage",
    })
    if not partial or "id" in note:
        identifier(note.get("id"))
    require(note.get("kind") in ("comment", "image", "replace", "evidence", "format", "insert_page"), "不支持的批注类型")
    page = note.get("page")
    require(type(page) is int and 1 <= page <= state["versions"][-1]["count"], "页码无效")
    check(type(note.get("ver")) is int and note["ver"] == state["version"], "批注属于其他版本")
    string(note.get("body", ""), 3000, partial)
    string(note.get("section", ""), 512, True)
    string(note.get("quote", ""), 20000, True)
    if "key" in note:
        require(isinstance(note["key"], str) and re.fullmatch(rf"{page}\.\d{{1,9}}", note["key"]))
    if "area" in note:
        require(type(note["area"]) is bool)
    for key in ("offsetBefore", "offsetAfter"):
        if key in note:
            require(type(note[key]) in (int, float) and 0 <= note[key] <= 1)
    require(note.get("scope") in (None, "page", "document"))
    for key, size, limit in (("rects", 4, 512), ("path", 2, 16000)):
        points = note.get(key, [])
        require(isinstance(points, list) and len(points) <= limit, "选区过大，请拆分")
        for row in points:
            coords(row, size)
    if note["kind"] == "replace" and not partial:
        require(note["body"].strip() != note.get("quote", "").strip(), "替换文本与原文相同")
    if "path" in note:
        require(note.get("area") and note.get("rects") and len(note["path"]) >= 2)
    if note["kind"] == "insert_page":
        after = note.get("afterPage")
        require(type(after) is int and 0 <= after <= state["versions"][-1]["count"]
                and page == max(1, after) and not note.get("rects") and not note.get("key")
                and not note.get("scope"), "插页位置无效")
    else:
        require("afterPage" not in note)
    if note["kind"] != "image":
        require("method" not in note, "只有插图请求能指定绘制方式")
    if "vector" in note:
        require(type(note["vector"]) is bool or (partial and note["vector"] is None))
    if "caption" in note:
        string(note["caption"], 120, True)
    if note["kind"] == "image":
        if "method" in note:
            require(note["method"] in ("ai_bitmap", "ai_vector", "tikz", "mermaid")
                    and note.get("vector") is (note["method"] != "ai_bitmap"), "插图类型和矢量设置不符")
        require(note.get("place") in ("段前", "段后", "替换选中区域的原图"), "缺少插入位置")
        if not partial:
            require(note.get("rects") and type(note.get("count")) is int and note["count"] == 1
                    and type(note.get("vector")) is bool
                    and note.get("requiresApproval") is True, "请指定一张图的位置、矢量需求和确认方式")
            if note["place"].startswith("替换"):
                require(note.get("area") is True, "替换图片需要框选原图")


def validate_draft(draft, state):
    require(isinstance(draft, dict) and set(draft) == {"notes", "quick", "edit"})
    notes = draft["notes"]
    require(isinstance(notes, list) and len(notes) <= 500, "本轮批注数量超出限制")
    for note in notes:
        validate_note(note, state)
    require(len({n["id"] for n in notes}) == len(notes), "批注编号重复")
    if draft["edit"] is not None:
        validate_note(draft["edit"], state, partial=True)
    quick = draft["quick"]
    if quick is not None:
        require(isinstance(quick, dict) and set(quick) == {"body", "scope"} and type(quick.get("scope")) is int and
                0 <= quick["scope"] <= state["versions"][-1]["count"])
        string(quick.get("body"), 3000)


def browser_update(state, action, body):
    require(isinstance(body, dict))
    active = state["active"]
    if action == "decision":
        check(state["status"] == "preview" and active and active["id"] == body.get("batch"))
        candidate = active["candidate"]
        check(candidate["id"] == body.get("candidate"), "该图已经更新，请重新查看")
        choice = body.get("choice")
        require(choice in ("accept", "skip", "edit"))
        message = string(body.get("message", ""), 3000, choice != "edit")
        candidate.update(choice=choice, message=message)
        state.update(status="decided", message="已提交插图意见")
        return
    require(type(body.get("base")) is int and type(body.get("revision")) is int)
    if action == "submit":
        key = identifier(body.get("id"))
        for batch in ([active] if active else []) + state["batches"]:
            if batch["id"] == key:
                check((batch["base"], batch["revision"]) == (body.get("base"), body.get("revision")),
                      "提交编号已经使用")
                return
    # Only an identical version and draft may be acknowledged again after a lost finish response.
    check(body["base"] == state["version"] and body["revision"] == state["revision"])
    check(state["status"] == "reviewing" or (action == "finish" and state["status"] == "finished"))
    if action == "draft":
        draft = body.get("draft")
        validate_draft(draft, state)
        if draft != state["draft"]:
            state.update(draft=draft, revision=state["revision"] + 1, message="")
    elif action == "submit":
        draft = state["draft"]
        require(draft["notes"] and not draft["edit"] and not draft["quick"], "请先完成并保存本轮意见")
        frozen = {"id": key, "base": state["version"], "revision": state["revision"],
                  "notes": draft["notes"], "figures": []}
        state.update(status="queued", active=frozen, draft=empty(), message="已提交，等待 Agent 接收")
    elif action == "finish":
        require(state["draft"] == empty() or body.get("keepDraft") is True, "请确认保留未提交的草稿")
        state.update(status="finished", message="审阅已完成")
    else:
        raise ValueError("未知操作")


def working(state, key):
    batch = state["active"]
    check(batch and key == batch["id"] and state["status"] == "working", "批次未接收、已结束或正在等待插图确认")
    return batch


def accepted(batch, note_id):
    return next((f for f in batch["figures"] if f["note"] == note_id and
                 f["choice"] in ("accept", "skip")), None)


def picture(root, item):
    return root / (item["id"] + "." + item["format"])


def job(root, state, batch, event):
    version = state["versions"][-1]
    pages = manifest(root, version)["pages"]
    notes = []
    for note in batch["notes"]:
        page = note["page"]
        blocks = pages[page-1]["blocks"]
        anchor = next((i for i, block in enumerate(blocks) if block["id"] == note.get("key")), None)
        context = {}
        if anchor is not None:
            context = {"block": blocks[anchor]["text"],
                       "previous": blocks[anchor-1]["text"][-120:] if anchor else "",
                       "next": blocks[anchor+1]["text"][:120] if anchor+1 < len(blocks) else ""}
        if note["kind"] == "insert_page":
            after = note["afterPage"]
            left = pages[after-1]["blocks"] if after else []
            right = pages[after]["blocks"] if after < len(pages) else []
            context = {"after_page": after or None, "before_page": after+1 if after < len(pages) else None,
                       "previous": " ".join(b["text"] for b in left[-3:])[-240:],
                       "next": " ".join(b["text"] for b in right[:3])[:240]}
        if note["kind"] == "image":
            method = note.get("method", "ai_vector" if note["vector"] else "ai_bitmap")
            note = {**note, "method": method, "ai": method in ("ai_bitmap", "ai_vector")}
        notes.append({**note, "context": context,
                      "page_image": str(root / version["dir"] / f"page-{page}.png")})
    figures = []
    for item in batch["figures"]:
        preview = picture(root, item)
        figure = {**item, "image": str(preview)}
        if "vector_format" in item:
            figure["vector_file"] = str(preview.with_suffix(item["vector_format"]))
        figures.append(figure)
    return {"event": event, "batch": batch["id"], "version": batch["base"],
            "source": version["source"], "source_sha": version["source_sha"], "format": version["format"],
            "editable_snapshot": str(root / version["dir"] / version["editable"]),
            "pdf": str(root / version["dir"] / "report.pdf"), "pdf_sha": version["sha"],
            "notes": notes, "figures": figures}


def running(server):
    from http.client import HTTPConnection, HTTPException

    if not server:
        return False
    client = HTTPConnection("127.0.0.1", server["port"], timeout=2)
    try:
        client.request("GET", "/health")
        data = json.loads(client.getresponse().read(2048))
        return isinstance(data, dict) and data.get("instance") == server["instance"]
    except (OSError, HTTPException, ValueError):
        return False
    finally:
        client.close()


def pending_guidance(state):
    setup = state["setup"]
    notes = setup.get("guidance", [])
    pending = notes[setup.get("acknowledged", 0):]
    return {"guidance": pending, "through": len(notes)} if pending else {}


def wait(root: Path, timeout=0, recover=False, on_draft=None):
    """No default deadline. Only a committed batch or an explicit decision releases the agent."""
    deadline = time.monotonic() + timeout if timeout else None
    last_notes = []
    next_probe = 0
    state = read(root)
    while True:
        status = state["status"]
        if status == "finished":
            return {"event": "review.finished", "version": state["version"]}
        if not state["server"] or time.monotonic() >= next_probe:
            if not running(state["server"]):
                return {"event": "review.paused", "session": str(root)}
            next_probe = time.monotonic() + 15
        if status == "reviewing" and on_draft and state["draft"]["notes"] != last_notes:
            last_notes = state["draft"]["notes"]
            on_draft({"event": "draft.saved", "revision": state["revision"], "notes": last_notes})
        if status in ("intake_queued", "drafting"):
            with transaction(root) as current:
                if current["seq"] != state["seq"]:
                    state = current
                    continue
                check(status != "drafting" or recover, "要求已接收，原进程退出后可用 wait --recover 取回")
                record = current["setup"]["record"]
                path = root / f"intake-{current['revision']}.json"
                if not path.exists():
                    with path.open("x", encoding="utf-8") as output:
                        output.write(pack(record))
                check(path.read_text(encoding="utf-8") == pack(record), "写作要求文件已变化，请核对。")
                current.update(status="drafting", message="Agent 已接收写作要求")
            return {"event": "intake.submitted", "intake": str(path), "answers": record,
                    **pending_guidance(current)}
        if status in ("queued", "decided", "working"):
            with transaction(root) as current:
                if current["seq"] != state["seq"]:
                    state = current
                    continue
                batch = current["active"]
                if status == "working":
                    check(recover, "批次已被接收，确认原处理进程已退出后用 wait --recover 取回")
                if status == "decided":
                    batch["figures"].append(batch.pop("candidate"))
                current.update(status="working", message="Agent 已接收，正在处理")
            event = {"queued": "batch.submitted", "decided": "figure.decision", "working": "batch.recovered"}
            return job(root, current, batch, event[status])
        remaining = min(15, deadline - time.monotonic()) if deadline else 15
        if remaining <= 0:
            return {"event": "waiting", "status": status}
        state = state_after(root, state["seq"], remaining) or read(root)
