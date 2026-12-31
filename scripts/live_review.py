"""Local DueDone review. The current chat waits for edits, no extra model or account."""
from __future__ import annotations

import argparse
from contextlib import suppress
import hmac
from io import BytesIO
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import sqlite3
import subprocess
import sys
import time
import tempfile
from urllib.parse import parse_qs, urlsplit
import webbrowser

from office_export import OFFICES
from report_pair import DeliveryError, FORMATS, deliver, office_details, prepare
from report_layout import layout_rules
from review_pages import changes, digest, manifest
from review_live import Preview, follow, stop_following
from review_setup import MAX_FILE, new_setup, setup_update
from review_session import (
    Conflict, accepted, browser_update, check, database, for_browser, initialize, pack,
    pending_guidance, picture, read, require, running, state_after, string, transaction, wait, working,
)

ASSETS = Path(__file__).resolve().parents[1]
WEB = ASSETS / "skill-assets" / "review"
STATIC = {"/": WEB / "index.html", "/logo.png": ASSETS / "assets" / "logo.png",
          **{"/" + filename: WEB / filename for filename in
             ("review.css", "review.js", "icons.svg", "sync.js", "setup.js", "setup.css")}}
LIMIT = 2 * 1024 * 1024
# Do not depend on Windows registry associations, particularly for .js files.
WEB_TYPES = {".js": "text/javascript", ".css": "text/css", ".html": "text/html",
             ".svg": "image/svg+xml", ".png": "image/png"}


class Handler(BaseHTTPRequestHandler):
    server_version = "DueDone"
    sys_version = ""
    timeout = 12

    def log_message(self, *args):
        pass

    def reply(self, status, data=None, mime=None):
        if mime is None:
            data = pack(data).encode("utf-8") if data is not None else b""
            mime = "application/json; charset=utf-8"
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'self'; "
                         "img-src 'self' blob:; style-src 'self' 'unsafe-inline'; connect-src 'self'; "
                         "frame-ancestors 'none'; form-action 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(data)

    def dispatch(self):
        root = self.server.root
        host = "127.0.0.1:" + str(self.server.server_port)
        origin = self.headers.get("Origin")
        post = self.command == "POST"
        if (self.headers.get("Host") != host or
                ((post or origin is not None) and origin != "http://" + host)):
            return self.reply(403)
        url = urlsplit(self.path)
        if not post and url.path in STATIC:
            file = STATIC[url.path]
            return self.reply(200, file.read_bytes(), WEB_TYPES[file.suffix])
        if not post and url.path == "/health":
            return self.reply(200, {"instance": self.server.instance})
        auth = self.headers.get("Authorization", "")
        if not auth.isascii() or not hmac.compare_digest(auth, "Bearer " + self.server.token):
            return self.reply(401, {"error": "审阅链接已失效，请从当前会话重新打开"})
        if post:
            action = url.path.removeprefix("/api/")
            setup = action in ("intake", "upload", "link", "remove", "guidance", "layout")
            if not url.path.startswith("/api/") or not (setup or action in ("draft", "submit", "finish", "decision")):
                return self.reply(404)
            upload = action == "upload"
            mime = "application/octet-stream" if upload else "application/json"
            if self.headers.get_content_type() != mime or self.headers.get("Transfer-Encoding"):
                return self.reply(415)
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= (MAX_FILE if upload else LIMIT):
                return self.reply(413, {"error": "单份文件限 32 MB" if upload else "内容过长，请分批提交"})
            data = self.rfile.read(size)
            require(len(data) == size, "文件传输中断")
            if upload:
                query = parse_qs(url.query)
                body = {k: query.get(k, [""])[0] for k in ("name", "role", "revision")}
                body["revision"] = int(body["revision"])
            else:
                body = json.loads(data)
            if action == "layout":
                require(isinstance(body, dict))
                return self.reply(200, layout_rules(string(body.get("requirements", ""), 12000, True),
                                                    string(body.get("layout", ""), 1200, True)))
            with transaction(root) as state:
                check((state["server"] or {}).get("instance") == self.server.instance)
                if setup:
                    try:
                        setup_update(root, state, action, body, data if upload else None)
                    except Conflict:
                        raise
                    except ValueError as error:
                        return self.reply(400, {"error": str(error)})
                else:
                    browser_update(state, action, body)
                    if action == "finish":
                        # A failed copy rolls back the finish before either the browser or waiter sees it.
                        deliver(root, state["versions"][-1], Path(state["output"]))
            return self.reply(200, for_browser(state))

        if url.path == "/api/state":
            seq = int(parse_qs(url.query).get("after", ["-1"])[0])
            update = state_after(root, seq)
            if update and seq == -1:
                update["instance"] = self.server.instance  # Same public identifier as /health.
            return self.reply(200, for_browser(update)) if update else self.reply(204)
        state = read(root)
        hit = re.fullmatch(r"/api/(v|live)/(\d+)/(pages|diff|(?:page|thumb)-(\d+)\.png)", url.path)
        if hit:
            n, asset = int(hit[2]), hit[3]
            if hit[1] == "live":
                version = state.get("live", {})
                if state["status"] not in ("working", "drafting") or n != version.get("id") or asset == "diff":
                    return self.reply(404)
            elif 1 <= n <= state["version"]:
                version = state["versions"][n-1]
            else:
                return self.reply(404)
            if asset == "diff":
                return self.reply(200, changes(root, state["versions"][n-2], version) if n > 1 else [])
            try:
                if asset == "pages":
                    return self.reply(200, manifest(root, version))
                if 1 <= int(hit[4]) <= version["count"]:
                    return self.reply(200, (root / version["dir"] / asset).read_bytes(), "image/png")
            except FileNotFoundError:
                if hit[1] == "live":
                    return self.reply(404)
                raise
        if url.path.startswith("/api/figure/"):
            for batch in state["batches"] + ([state["active"]] if state["active"] else []):
                for f in batch["figures"] + ([batch["candidate"]] if batch.get("candidate") else []):
                    if url.path == "/api/figure/" + f["id"]:
                        return self.reply(200, picture(root, f).read_bytes(), "image/" + f["format"])
        return self.reply(404)

    def do_GET(self):
        try:
            self.dispatch()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, TimeoutError):
            pass
        except Conflict as exc:
            self.reply(409, {"error": str(exc)})
        except DeliveryError as exc:
            self.reply(422, {"error": str(exc)})
        except (ValueError, UnicodeError, RecursionError, OverflowError):
            self.reply(400, {"error": "批注数据、选区或图片设置无效，请检查后重试"})
        except (OSError, sqlite3.Error):
            self.reply(503, {"error": "无法读取或保存会话，请检查本机存储"})

    do_POST = do_GET


def serve(root):
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as http:
        http.timeout = .35
        http.root = root
        http.token = secrets.token_urlsafe(32)
        http.instance = secrets.token_hex(16)
        with transaction(root) as state:
            check(not state["server"], "另一进程已启动本会话")
            state["server"] = {"port": http.server_port, "token": http.token, "instance": http.instance,
                               "pid": os.getpid(), "live": True, "sketch": True}
        preview = Preview(root, http.instance)
        closing = None
        try:
            with database(root) as db:
                previous = None
                while True:
                    http.handle_request()
                    tick = db.execute("PRAGMA data_version").fetchone()[0]
                    if tick != previous:
                        previous = tick
                        state = read(root)
                    if (state["server"] or {}).get("instance") != http.instance:
                        break
                    preview.poll(state)
                    if state["status"] == "finished":
                        closing = closing or time.monotonic()
                        if time.monotonic() - closing > 2:
                            break
        finally:
            preview.config = None
            with transaction(root) as state:
                if (state["server"] or {}).get("instance") == http.instance:
                    state["server"] = None


def stop(root):
    with transaction(root) as state:
        server = state["server"]
        state["server"] = None
    # On Windows a paused process may still hold the SQLite database and
    # server.log open. Wait for that instance to exit before returning control.
    if os.name == "nt" and server and server.get("pid"):
        import _winapi
        try:
            handle = _winapi.OpenProcess(_winapi.SYNCHRONIZE, False, server["pid"])
        except OSError:
            return  # Already exited or no longer accessible.
        try:
            if _winapi.WaitForSingleObject(handle, 5000) == _winapi.WAIT_TIMEOUT:
                raise RuntimeError("已暂停审阅，后台任务仍在退出，请稍后再移动会话目录。")
        finally:
            _winapi.CloseHandle(handle)


def files(root, version):
    folder = root / version["dir"]
    return {"format": version["format"], "pages": version["count"], **office_details(version),
            "editable_snapshot": str(folder / version["editable"]),
            "pdf": str(folder / "report.pdf"), "pdf_sha": version["sha"]}


def launch(root, no_open):
    state = read(root)
    old = state["server"]
    if state["status"] == "finished":
        raise ValueError("此轮审阅已结束。可从最新的 PDF 开启新的会话。")
    if not running(old):
        with transaction(root) as state:
            check(state["server"] == old)
            state["server"] = None
        with (root / "server.log").open("ab") as log:
            opts = ({"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS}
                    if os.name == "nt" else {"start_new_session": True})
            child = subprocess.Popen(
                [sys.executable, "-B", str(Path(__file__).resolve()), "_serve", "--session", str(root)],
                stdin=subprocess.DEVNULL, stdout=log, stderr=log, **opts,
            )
        for _ in range(120):
            server = read(root)["server"]
            if running(server):
                break
            if child.poll() is not None:
                raise ValueError("本地预览未启动，请查看会话中的 server.log")
            time.sleep(.05)
        else:
            raise ValueError("启动超时，可用 resume 恢复原会话")
    else:
        server = old
    url = f"http://127.0.0.1:{server['port']}/#{server['token']}"
    opened = False
    if not no_open:
        with suppress(webbrowser.Error, OSError):
            opened = webbrowser.open_new_tab(url)
    return {"event": "review.ready" if state["version"] else "setup.ready", "session": str(root),
            "url": url, "browser_requested": opened, "version": state["version"],
            **(files(root, state["versions"][-1]) if state["version"] else {})}


def add_figure(root, args):
    from PIL import Image

    require(0 < args.image.stat().st_size <= 32 * 1024 * 1024, "预览图限 32 MB")
    blob_id = secrets.token_hex(16)
    candidate = {"id": blob_id, "note": args.note}
    vector = file = None
    try:
        suffix = args.image.suffix.lower()
        if suffix in (".pdf", ".svg"):
            from vector_figure import vector_assets

            vector = root / (blob_id + suffix)
            shutil.copyfile(args.image, vector)
            _, preview = vector_assets(vector)
            candidate.update(vector_format=suffix, vector_sha=digest(vector))
        else:
            preview = args.image.read_bytes()
        with Image.open(BytesIO(preview)) as image:
            require(image.format in ("PNG", "JPEG") and image.width * image.height <= 40_000_000,
                    "预览需使用 PNG、JPEG、静态 SVG 或单页 PDF，最大 4000 万像素")
            candidate["format"] = image.format.lower()
            image.verify()
        file = picture(root, candidate)
        file.write_bytes(preview)
        candidate["sha"] = digest(file)
        with transaction(root) as state:
            batch = working(state, args.batch)
            require(any(n["id"] == args.note and n["kind"] == "image" for n in batch["notes"]),
                    "本批次没有对应的插图请求")
            check(not accepted(batch, args.note), "该插图已经处理")
            batch["candidate"] = candidate
            state.update(status="preview", message="请在文稿中确认候选插图")
    except Exception:
        for path in (file, vector):
            if path:
                path.unlink(missing_ok=True)
        raise
    return {"event": "figure.ready", "candidate": blob_id}


def first_draft(root, args):
    initial = read(root)
    check(initial["status"] == "drafting", "请先用 wait 接收已提交的写作要求")
    unread = "还有写作意见待处理，请用 status 核对，处理后用 progress --ack 确认。"
    check(not pending_guidance(initial), unread)
    args.intake = root / f"intake-{initial['revision']}.json"
    check(args.intake.read_text(encoding="utf-8") == pack(initial["setup"]["record"]), "写作要求文件已变化。")
    version = prepare(root, args)
    try:
        with transaction(root) as state:
            check(state["status"] == "drafting" and state["revision"] == initial["revision"])
            check(not pending_guidance(state) and state["setup"].get("guidance") == initial["setup"].get("guidance"), unread)
            old_live = stop_following(state)
            state["versions"].append(version)
            state.update(status="reviewing", message="", version=1, revision=state["revision"]+1,
                         title=state["setup"]["form"].get("title") or args.source.stem)
    except Exception:
        shutil.rmtree(root / version["dir"], ignore_errors=True)
        raise
    if old_live:
        shutil.rmtree(root / old_live, ignore_errors=True)
    return {"event": "report.published", "version": 1, **files(root, version)}


def publish(root, args):
    initial = read(root)
    batch = working(initial, args.batch)
    for note in batch["notes"]:
        if note["kind"] == "image":
            verdict = accepted(batch, note["id"])
            check(verdict, "有插图等待用户确认或调整，请先完成图稿审阅")
            file = picture(root, verdict)
            check(digest(file) == verdict["sha"], "图稿已变化，请重新确认")
            if "vector_format" in verdict:
                check(digest(file.with_suffix(verdict["vector_format"])) == verdict["vector_sha"],
                      "矢量图已变化，请重新确认")
    previous = initial["versions"][-1]
    args.office = args.office or previous.get("office_request")
    args.preferred_office = previous.get("office")
    require(FORMATS.get(args.source.suffix.lower()) == previous["format"], "同一审阅会话须保持源格式")
    check(digest(Path(previous["source"])) == previous["source_sha"],
          "原始源文件已变化。请核对外部修改，保留副本后再继续。")
    version = prepare(root, args)
    try:
        with transaction(root) as state:
            check(initial["version"] == state["version"] and state["active"] == batch)
            current = working(state, args.batch)
            current.update(summary=string(args.summary, 2000), version=state["version"]+1)
            state["batches"].append(current)
            state["versions"].append(version)
            old_live = stop_following(state)
            state.update(version=current["version"], active=None, status="reviewing",
                         message="", revision=state["revision"]+1)
    except Exception:
        shutil.rmtree(root / version["dir"], ignore_errors=True)
        raise
    if old_live:
        shutil.rmtree(root / old_live, ignore_errors=True)
    return {"event": "report.published", "version": state["version"], **files(root, version)}


def emit(value):
    print(pack(value), flush=True)


def failure(exc):
    result = {"error": str(exc)}
    winerror = getattr(exc, "winerror", None)
    if winerror in (32, 33) or isinstance(exc, PermissionError):
        result.update(code="file_access", hint="检查文件占用与目录写权限。保留原稿和会话，改用可写的工作副本或新交付目录。")
    elif winerror == 206:
        result.update(code="path_length", hint="使用较短的本地工作路径，不要覆盖原稿。")
    elif winerror in (39, 112) or getattr(exc, "errno", None) == 28:
        result.update(code="disk_full", hint="检查临时目录与交付目录所在磁盘的剩余空间。")
    elif isinstance(exc, ImportError):
        result.update(code="dependency", hint="在运行技能的同一 Python 环境中检查 requirements.txt。")
    elif isinstance(exc, sqlite3.Error):
        result.update(code="session_store", hint="核对本地会话目录和 SQLite 文件。保留现有会话，先用 status 检查。")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    descriptions = {
        "setup": "在浏览器中确认写作要求与材料", "first": "将首稿发布到原设置页面",
        "export": "从源文件导出可编辑原件与 PDF，不开启审阅",
        "deliver": "从已结束的审阅会话恢复最终交付",
        "start": "发布首稿并在本机打开浏览器", "resume": "恢复会话或重新打开浏览器",
        "wait": "等待提交、候选图决策或明确结束", "status": "查看会话与草稿",
        "progress": "显示本批次当前进度", "figure": "将一张候选图交用户审阅",
        "publish": "发布已核验的新版 PDF", "return": "交还意见，保留草稿",
        "stop": "关闭本机服务并保留会话", "_serve": "内部 HTTP 服务",
    }
    for name, description in descriptions.items():
        cmd = commands.add_parser(name, help=description)
        if name != "export":
            cmd.add_argument("--session", type=Path, required=True)
        if name == "setup":
            cmd.add_argument("--project-root", type=Path, help="允许指定已有材料的本地项目目录")
            cmd.add_argument("--prefill", type=Path, help="从对话中确认过的部分写作选项 JSON")
        if name in {"start", "first", "publish", "export", "progress"}:
            cmd.add_argument("--source", type=Path, required=name != "progress",
                             help="指定要实时预览的工作副本" if name == "progress" else "DOCX、LaTeX 或 Typst 入口")
            cmd.add_argument("--project-root", type=Path)
            if name not in {"first", "progress"}:
                cmd.add_argument("--intake", type=Path)
            cmd.add_argument("--latex-engine", choices=["xelatex", "lualatex", "pdflatex"], default="xelatex")
            cmd.add_argument("--office", choices=OFFICES, help="选择 DOCX 导出接口，默认自动探测并沿用上次选择")
        if name in {"setup", "start", "deliver", "export"}:
            cmd.add_argument("--output", type=Path, required=name != "deliver", help="新建的最终交付目录")
        if name == "start":
            cmd.add_argument("--title")
        if name in {"setup", "start", "resume"}:
            cmd.add_argument("--no-open", action="store_true")
        if name in {"publish", "progress", "figure", "return"}:
            cmd.add_argument("--batch", required=name in {"publish", "figure"})
        if name == "publish":
            cmd.add_argument("--summary", required=True)
        if name in {"progress", "return"}:
            cmd.add_argument("--message", required=True)
        if name == "progress":
            cmd.add_argument("--step", metavar="N/T", help="当前计划步骤与总步数，例如 3/9")
            cmd.add_argument("--ack", type=int, help="确认已处理至第 N 条首稿写作意见")
        if name == "figure":
            cmd.add_argument("--note", required=True)
            cmd.add_argument("--image", type=Path, required=True)
        if name == "wait":
            cmd.add_argument("--recover", action="store_true")
        if name in {"setup", "first", "start", "resume", "figure", "publish", "wait", "return"}:
            if name != "wait":
                cmd.add_argument("--wait", action=argparse.BooleanOptionalAction,
                                 help="等待下一次操作。交互式会话在发布后默认继续等待")
            cmd.add_argument("--timeout", type=int, default=0, help="仅限制本次等待的秒数，默认不超时")
            cmd.add_argument("--watch", action="store_true", help="等待时输出草稿事件，不触发改稿")
    args = parser.parse_args()
    action = args.command
    if action == "export":
        with tempfile.TemporaryDirectory(prefix="duedone-pair-") as tmp:
            folder = Path(tmp)
            emit(deliver(folder, prepare(folder, args), args.output.expanduser()))
        return
    root = args.session.expanduser().resolve()
    if action == "deliver":
        state = read(root)
        check(state["status"] == "finished", "请先在浏览器中完成审阅")
        emit(deliver(root, state["versions"][-1], args.output or Path(state["output"])))
        return
    if hasattr(args, "timeout"):
        require(args.timeout >= 0)
        if args.watch and getattr(args, "wait", None) is False:
            parser.error("--watch 需要等待，不能和 --no-wait 一起使用")
        if action in {"first", "publish", "figure", "return"} and args.wait is None:
            args.wait = read(root).get("interactive", False)
    if action == "_serve":
        serve(root)
        return
    if action in {"setup", "start"}:
        title = string(args.title or args.source.stem, 260) if action == "start" else "新报告"
        output = args.output.expanduser().absolute()
        require(not (output.exists() or output.is_symlink() or root.is_relative_to(output.resolve())
                     or output.resolve().is_relative_to(root)),
                "请指定一个新的交付目录，并将审阅会话保存在其外部。")
        root.mkdir(mode=0o700, parents=True, exist_ok=False)
        try:
            interactive = bool(args.wait or args.watch)
            if action == "setup":
                initialize(root, title, None, output, interactive, new_setup(root, args.project_root, args.prefill))
            else:
                initialize(root, title, prepare(root, args), output, interactive)
        except Exception:
            shutil.rmtree(root, ignore_errors=True)
            raise
    if action in {"setup", "start", "resume"}:
        emit(launch(root, args.no_open))
    elif action == "status":
        data = read(root)
        emit({"connected": running(data["server"]), **for_browser(data),
              **(files(root, data["versions"][-1]) if data["version"] else {})})
    elif action == "stop":
        stop(root)
        emit({"event": "review.paused"})
    elif action == "figure":
        emit(add_figure(root, args))
    elif action == "first":
        emit(first_draft(root, args))
    elif action == "publish":
        emit(publish(root, args))
    elif action in {"return", "progress"}:
        old_live = None
        feedback = {}
        with transaction(root) as state:
            state["message"] = string(args.message, 1000)
            if action == "progress" and args.step is not None:
                require(re.fullmatch(r"[1-9]\d{0,2}/[1-9]\d{0,2}", args.step, re.ASCII),
                        "请用 --step 3/9 指定步骤，每项为 1 至 999 的整数")
                current, total = map(int, args.step.split("/"))
                require(current <= total, "当前步骤不能超过总步数")
                state["step"] = args.step
            if state["status"] == "drafting" and args.batch is None:
                if action == "return":
                    old_live = stop_following(state)
                    state.update(status="setup", revision=state["revision"]+1)
                else:
                    if args.source:
                        follow(root, state, args)
                    if args.ack is not None:
                        setup = state["setup"]
                        require(setup.get("acknowledged", 0) <= args.ack <= len(setup.get("guidance", [])),
                                "请核对已处理的意见序号")
                        setup["acknowledged"] = args.ack
                    feedback = pending_guidance(state)
            else:
                require(getattr(args, "ack", None) is None, "--ack 仅用于首稿前的写作意见")
                batch = working(state, args.batch)
                if action == "progress" and args.source:
                    follow(root, state, args)
                if action == "return":
                    old_live = stop_following(state)
                    state["draft"]["notes"] = batch["notes"]
                    state.update(active=None, status="reviewing", revision=state["revision"]+1)
        if old_live:
            shutil.rmtree(root / old_live, ignore_errors=True)
        emit({"event": "batch.returned" if action == "return" else "batch.progress", **feedback})
    if action == "wait" or getattr(args, "wait", False) or getattr(args, "watch", False):
        event = wait(root, args.timeout, getattr(args, "recover", False), emit if args.watch else None)
        if event["event"] == "review.finished":
            state = read(root)
            event["delivery"] = deliver(root, state["versions"][-1], Path(state["output"]))
        emit(event)


if __name__ == "__main__":
    from portable_tools import activate
    activate()
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(130)
    except (OSError, ValueError, sqlite3.Error, RuntimeError, ImportError, subprocess.SubprocessError) as exc:
        print(pack(failure(exc)), file=sys.stderr)
        sys.exit(1)
