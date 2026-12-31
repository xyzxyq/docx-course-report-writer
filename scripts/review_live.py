"""Read-only render of the working copy. Only publish can advance the review version."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import secrets
import shutil
import signal
import subprocess
from threading import Thread
import time

from report_pair import FORMATS, prepare
from review_pages import digest, manifest
from review_session import check, require, transaction
from review_draft import IMAGES, sketch
from route_report_output import project_link


def run_preview(stale, cmd, *, timeout, **options):
    """Only cancel compilers in a private process group, never a user's Office session."""
    if os.name != "posix":
        return subprocess.run(cmd, timeout=timeout, **options)
    end = time.monotonic() + timeout
    with subprocess.Popen(cmd, start_new_session=True, **options) as child:
        try:
            while True:
                try:
                    out, err = child.communicate(timeout=.2)
                    return subprocess.CompletedProcess(cmd, child.returncode, out, err)
                except subprocess.TimeoutExpired:
                    if time.monotonic() >= end:
                        raise subprocess.TimeoutExpired(cmd, timeout)
                    if stale():
                        raise InterruptedError("工作副本已有更新")
        finally:
            if child.poll() is None:
                try:
                    os.killpg(child.pid, signal.SIGTERM)
                    child.wait(timeout=.4)
                except subprocess.TimeoutExpired:
                    os.killpg(child.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass


def follow(root, state, args):
    source = args.source.expanduser().resolve()
    project = (args.project_root or source.parent).expanduser().resolve()
    fmt = FORMATS.get(source.suffix.lower())
    if state["status"] == "drafting":
        require(source.is_file() and source.suffix.lower() in IMAGES | {".md"},
                "首稿前请指定 Markdown 草稿、PDF 或图片样张")
        require(source.is_relative_to(project) and project not in (project.parent, Path.home().resolve())
                and not root.is_relative_to(project)
                and not project.is_relative_to(root), "请使用独立工作目录，会话放在目录外")
        check((state["server"] or {}).get("sketch"), "请用 stop 和 resume 更新本机服务")
        state["tracking"] = dict(key=secrets.token_hex(12), source=str(source), project=str(project), sketch=True)
        state.setdefault("live", {})["phase"] = "building"
        return
    require(source.is_file() and fmt == state["versions"][-1]["format"], "请指定同格式的工作副本")
    require(not any(source.samefile(path) for v in state["versions"]
                    for path in (Path(v["source"]), root / v["dir"] / v["editable"]) if path.exists()),
            "请另存工作副本，保留已发布的源文件")
    if fmt != "docx":
        require(source.is_relative_to(project) and not root.is_relative_to(project),
                "入口须在独立的源码目录内，审阅会话须放在该目录外")
    check((state["server"] or {}).get("live"), "旧服务尚未支持实时预览。请先 stop 再 resume 恢复同一会话。")
    previous = state["versions"][-1]
    state["tracking"] = dict(key=secrets.token_hex(12), source=str(source), project=str(project),
                             engine=args.latex_engine, office=args.office or previous.get("office_request"),
                             preferred_office=previous.get("office"))
    state.setdefault("live", {})["phase"] = "building"


def stop_following(state):
    state.pop("step", None)
    state.pop("tracking", None)
    return state.pop("live", {}).get("dir")


def signature(config):
    source = Path(config["source"])
    paths = []
    if source.suffix.lower() == ".docx" or (config.get("sketch") and source.suffix.lower() != ".md"):
        paths.append(source)
    else:
        # Watch local includes, bibliography and artwork as well as the entry file.
        for parent, dirs, names in os.walk(config["project"]):
            keep = []
            for d in dirs:
                try:
                    if not d.startswith(".") and d != "__pycache__" and not project_link(Path(parent) / d):
                        keep.append(d)
                except OSError:
                    continue
            dirs[:] = keep
            paths.extend(Path(parent) / name for name in names if not name.startswith((".", "~$"))
                         and (not config.get("sketch") or Path(name).suffix.lower() in IMAGES | {".md"}))
    stamps = []
    for path in paths:
        try:
            info = path.lstat()
            stamps.append((str(path), info.st_ino, info.st_size, info.st_mtime_ns))
        except OSError:
            stamps.append((str(path),))
    return config["key"], sorted(stamps)


class Preview:
    """Coalesce rapid saves and render off the HTTP thread, one build at a time."""
    def __init__(self, root, instance):
        self.root = root
        self.instance = instance
        self.worker = self.config = None

    def poll(self, state):
        self.config = state.get("tracking") if state["status"] in ("working", "drafting") else None
        if self.config and not (self.worker and self.worker.is_alive()):
            self.worker = Thread(target=self.watch)
            self.worker.start()

    def watch(self):
        # Directory scans as well as compilation must stay off the loopback server thread.
        seen = sent = None
        while config := self.config:
            stamp = signature(config)
            if stamp == seen and stamp != sent:
                sent = stamp
                self.render(config, stamp)
            seen = stamp
            time.sleep(.2)

    def current(self, state, config):
        return (state["status"] in ("working", "drafting") and state.get("tracking") == config
                and (state["server"] or {}).get("instance") == self.instance)

    def render(self, config, stamp):
        with transaction(self.root) as state:
            if not self.current(state, config):
                return
            live = state["live"]
            live["phase"] = "building"
            previous = live if "dir" in live or config.get("sketch") else state["versions"][-1]
        discard = None
        try:
            source = Path(config["source"])
            require(source == source.resolve() and source.is_file(), "工作副本已移动")
            if config.get("sketch"):
                version = sketch(self.root, source, Path(config["project"]))
                discard = version["dir"]
                if signature(config) != stamp:
                    return
                with transaction(self.root) as state:
                    if not self.current(state, config):
                        return
                    state["live"] = dict(phase="ready", id=state["seq"] + 1, **version)
                discard = live.get("dir")
                return
            def runner(cmd, **options):
                return run_preview(lambda: self.config != config or signature(config) != stamp, cmd, **options)

            args = argparse.Namespace(command="progress", source=source, project_root=Path(config["project"]),
                                      office=config.get("office"), preferred_office=config.get("preferred_office"),
                                      latex_engine=config["engine"], intake=None, runner=runner)
            version = prepare(self.root, args)
            discard = version["dir"]
            if signature(config) != stamp:
                return
            before = manifest(self.root, previous)
            after = manifest(self.root, version)
            # Old snapshots predate per-page hashes. A moved link target alone does not repaint its source.
            for i, page in enumerate(before["pages"], 1):
                if "image" not in page:
                    page["image"] = digest(self.root / previous["dir"] / f"page-{i}.png")
            changed = [i for i, page in enumerate(after["pages"], 1)
                       if i > len(before["pages"]) or page["image"] != before["pages"][i-1]["image"]]
            with transaction(self.root) as state:
                if not self.current(state, config):
                    return
                if before == after:
                    state["live"]["phase"] = "ready"
                    return
                noted = {n["page"] for n in state["active"]["notes"]}
                page = next((i for i in changed if i in noted), changed[0] if changed else version["count"])
                old = before["pages"][page-1]["blocks"] if page <= len(before["pages"]) else []
                texts = {block["text"] for block in old}
                box = next((b["box"] for b in after["pages"][page-1]["blocks"] if b["text"] not in texts), None)
                state["live"] = dict(phase="ready", id=state["seq"] + 1, dir=version["dir"],
                                     count=version["count"], page=page if changed else None, box=box)
            discard = live.get("dir")
        except Exception:
            # A partial save or compilation error must not replace the last readable PDF.
            if signature(config) != stamp:
                return
            with transaction(self.root) as state:
                if self.current(state, config):
                    state["live"]["phase"] = "error"
        finally:
            if discard:
                shutil.rmtree(self.root / discard, ignore_errors=True)
